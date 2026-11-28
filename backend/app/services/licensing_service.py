"""Server-side licensing authority service: trial accounting, key validation, rate limiting, and signing."""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import hmac
import re
import time
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.licensing.crypto import (
    ensure_signing_keypair,
    format_activation_key_hint,
    generate_activation_key,
    get_public_key_pem,
    hash_activation_key,
    normalize_activation_key,
    sign_entitlement_token,
)
from app.licensing.policy import ALL_APP_FEATURES, FEATURE_POLICY, compute_authorized_features
from app.models.licensing import (
    InstallationTrial,
    IssuedLicense,
    LicenseActivation,
    LicenseAuditEvent,
)
from app.schemas.licensing import (
    AdminIssuedLicenseRead,
    AdminLicenseIssueRequest,
    AdminLicenseIssueResponse,
    EntitlementStatusResponse,
    FeaturePolicyItem,
)
from app.services.instructor_service import EDUCATIONAL_DISCLAIMER

MAX_HEARTBEAT_STEP_SECONDS = 90.0
IMPLAUSIBLE_HEARTBEAT_SECONDS = 120.0
DEVICE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")

_ACTIVATION_ATTEMPTS: dict[str, deque[float]] = defaultdict(deque)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def reset_rate_limiter() -> None:
    _ACTIVATION_ATTEMPTS.clear()


def _parse_iso_utc(raw: str | None) -> datetime | None:
    if not raw or not raw.strip():
        return None
    val = raw.strip()
    if val.endswith("Z"):
        val = val[:-1] + "+00:00"
    dt = datetime.fromisoformat(val)
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def _evaluate_judge_demo(
    settings: Settings, now: datetime
) -> tuple[bool, datetime | None, str | None]:
    """Validate owner-configured environment judge-demo authorization and expiry window."""
    if not settings.judge_demo_enabled:
        return False, None, None
    exp_raw = settings.judge_demo_expires_at
    exp_dt: datetime | None = None
    if exp_raw and exp_raw.strip():
        try:
            exp_dt = _parse_iso_utc(exp_raw)
        except ValueError:
            return (
                False,
                None,
                "Configured judge-demo expiry timestamp is invalid; falling back to standard trial and license rules.",
            )
    if exp_dt is not None and now >= exp_dt:
        return (
            False,
            exp_dt,
            "Authorized judge-demo evaluation window has expired; standard trial and license rules apply.",
        )
    return (
        True,
        exp_dt,
        f"Authorized demonstration profile active ({settings.judge_demo_event_name}).",
    )


def check_and_record_activation_rate_limit(settings: Settings, client_bucket: str) -> None:
    """Enforce sliding-window rate limiting on activation endpoints to block brute-force guessing."""
    now_mono = time.monotonic()
    window = max(10, settings.activation_rate_limit_window_seconds)
    max_attempts = max(1, settings.activation_rate_limit_max_attempts)
    dq = _ACTIVATION_ATTEMPTS[client_bucket]
    while dq and (now_mono - dq[0]) > window:
        dq.popleft()
    if len(dq) >= max_attempts:
        retry_after = max(1, int(window - (now_mono - dq[0])))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "code": "activation_rate_limited",
                "message": (
                    f"Too many activation attempts. Please wait {retry_after} seconds before retrying."
                ),
                "retry_after_seconds": retry_after,
            },
            headers={"Retry-After": str(retry_after)},
        )
    dq.append(now_mono)


def get_or_create_installation_id(settings: Settings) -> str:
    """Return persistent local installation UUID stored server-side outside browser storage."""
    settings.ensure_storage_dirs()
    id_file = settings.licensing_dir / "installation_id"
    if id_file.is_file():
        existing = id_file.read_text(encoding="utf-8").strip()
        if existing:
            return existing
    new_id = str(uuid.uuid4())
    id_file.write_text(new_id, encoding="utf-8")
    return new_id


def resolve_device_id(settings: Settings, device_header: str | None = None) -> str:
    """Use validated device identifier header for license slot tracking, falling back to installation ID."""
    if device_header and DEVICE_ID_RE.match(device_header.strip()):
        return device_header.strip()
    return get_or_create_installation_id(settings)


async def log_audit_event(
    db: AsyncSession,
    *,
    event_type: str,
    detail: str,
    installation_id: str | None = None,
    license_id: str | None = None,
    ip_hint: str | None = None,
) -> None:
    db.add(
        LicenseAuditEvent(
            event_type=event_type,
            installation_id=installation_id,
            license_id=license_id,
            detail=detail,
            ip_hint=ip_hint,
        )
    )


async def get_or_create_trial(
    db: AsyncSession, settings: Settings
) -> InstallationTrial:
    inst_id = get_or_create_installation_id(settings)
    res = await db.execute(
        select(InstallationTrial).where(InstallationTrial.installation_id == inst_id)
    )
    trial = res.scalar_one_or_none()
    if trial is None:
        trial = InstallationTrial(
            installation_id=inst_id,
            status="NOT_STARTED",
            allowance_seconds=settings.trial_allowance_seconds,
            consumed_seconds=0.0,
        )
        db.add(trial)
        await db.commit()
        await db.refresh(trial)
    return trial


async def _find_active_device_binding(
    db: AsyncSession, device_id: str
) -> tuple[LicenseActivation | None, IssuedLicense | None]:
    res = await db.execute(
        select(LicenseActivation, IssuedLicense)
        .join(IssuedLicense, LicenseActivation.license_id == IssuedLicense.id)
        .where(
            LicenseActivation.installation_id == device_id,
            LicenseActivation.active.is_(True),
        )
        .order_by(LicenseActivation.activated_at.desc())
        .limit(1)
    )
    row = res.first()
    if not row:
        return None, None
    return row[0], row[1]


async def _count_active_devices(db: AsyncSession, license_id: str) -> int:
    res = await db.execute(
        select(func.count(LicenseActivation.id)).where(
            LicenseActivation.license_id == license_id,
            LicenseActivation.active.is_(True),
        )
    )
    return int(res.scalar_one() or 0)


async def get_entitlement_status(
    db: AsyncSession,
    settings: Settings,
    *,
    device_id: str | None = None,
) -> EntitlementStatusResponse:
    """Compute authoritative server-side entitlement state and sign an Ed25519 response token."""
    ensure_signing_keypair(settings)
    trial = await get_or_create_trial(db, settings)
    effective_device_id = resolve_device_id(settings, device_id)
    now = _utc_now()

    activation, lic = await _find_active_device_binding(db, effective_device_id)
    license_active = False
    license_status: str | None = None
    license_plan: str | None = None
    license_key_hint: str | None = None
    license_expires_at: datetime | None = None
    active_devices = 0
    max_devices: int | None = None
    lic_features: list[str] | None = None

    if activation is not None and lic is not None:
        exp_at = _as_utc(lic.expires_at)
        is_revoked = lic.status == "revoked"
        is_expired = exp_at is not None and now >= exp_at
        license_plan = lic.plan_name
        license_key_hint = lic.key_hint
        license_expires_at = exp_at
        max_devices = lic.max_devices
        active_devices = await _count_active_devices(db, lic.id)

        if is_revoked:
            license_status = "revoked"
            activation.active = False
            activation.deactivated_at = now
            if trial.status == "ACTIVATED":
                trial.status = (
                    "EXPIRED"
                    if trial.consumed_seconds >= trial.allowance_seconds
                    else ("PAUSED" if trial.consumed_seconds > 0 else "NOT_STARTED")
                )
            await db.commit()
        elif is_expired:
            license_status = "expired"
            if trial.status == "ACTIVATED":
                trial.status = (
                    "EXPIRED"
                    if trial.consumed_seconds >= trial.allowance_seconds
                    else ("PAUSED" if trial.consumed_seconds > 0 else "NOT_STARTED")
                )
            await db.commit()
        else:
            license_active = True
            license_status = "active"
            lic_features = list(lic.authorized_features or ALL_APP_FEATURES)

    judge_demo_active = False
    judge_demo_exp: datetime | None = None
    judge_demo_reason: str | None = None

    # Check if cumulative trial exhausted or Judge Demo profile is active
    if not license_active:
        judge_demo_active, judge_demo_exp, judge_demo_reason = _evaluate_judge_demo(
            settings, now
        )
        if judge_demo_active:
            effective_state = "JUDGE_DEMO"
        else:
            if trial.consumed_seconds >= trial.allowance_seconds and trial.status != "EXPIRED":
                trial.status = "EXPIRED"
                trial.expired_at = now
                await db.commit()
                await db.refresh(trial)
            effective_state = (
                trial.status
                if trial.status in ("NOT_STARTED", "ACTIVE", "PAUSED", "EXPIRED")
                else (
                    "EXPIRED"
                    if trial.consumed_seconds >= trial.allowance_seconds
                    else ("PAUSED" if trial.consumed_seconds > 0 else "NOT_STARTED")
                )
            )
    else:
        effective_state = "ACTIVATED"

    authorized = compute_authorized_features(
        state=effective_state,
        license_features=lic_features,
        judge_demo_features=list(settings.judge_demo_allowed_features)
        if judge_demo_active
        else None,
    )
    granted_set = set(authorized)
    matrix = [
        FeaturePolicyItem(
            key=f.key,
            label=f.label,
            tier=f.tier,
            description=f.description,
            enabled=(f.key in granted_set),
        )
        for f in FEATURE_POLICY.values()
    ]

    remaining = round(max(0.0, float(trial.allowance_seconds) - float(trial.consumed_seconds)), 2)

    if effective_state == "ACTIVATED" and license_expires_at is not None:
        token_exp = min(
            (now + timedelta(days=30)).timestamp(),
            license_expires_at.timestamp(),
        )
    elif effective_state == "ACTIVATED":
        token_exp = (now + timedelta(days=30)).timestamp()
    elif effective_state == "JUDGE_DEMO":
        default_demo_exp = (now + timedelta(hours=24)).timestamp()
        token_exp = (
            min(default_demo_exp, judge_demo_exp.timestamp())
            if judge_demo_exp is not None
            else default_demo_exp
        )
    elif effective_state == "ACTIVE":
        token_exp = (now + timedelta(seconds=settings.trial_offline_grace_seconds)).timestamp()
    else:
        token_exp = (now + timedelta(minutes=15)).timestamp()

    token_payload = {
        "sub": effective_device_id,
        "inst": trial.installation_id,
        "state": effective_state,
        "features": authorized,
        "trial_remaining_seconds": remaining,
        "license_id": lic.id if license_active and lic is not None else None,
        "demo": bool(judge_demo_active),
        "iat": int(now.timestamp()),
        "exp": int(token_exp),
    }
    signed_token = sign_entitlement_token(token_payload, settings)

    return EntitlementStatusResponse(
        installation_id=trial.installation_id,
        state=effective_state,  # type: ignore[arg-type]
        trial_allowance_seconds=trial.allowance_seconds,
        trial_consumed_seconds=round(float(trial.consumed_seconds), 2),
        trial_remaining_seconds=remaining,
        trial_offline_grace_seconds=settings.trial_offline_grace_seconds,
        license_active=license_active,
        license_status=license_status,
        license_plan=license_plan,
        license_key_hint=license_key_hint,
        license_expires_at=license_expires_at,
        active_devices=active_devices,
        max_devices=max_devices,
        authorized_features=authorized,
        feature_matrix=matrix,
        entitlement_token=signed_token,
        public_key_pem=get_public_key_pem(settings),
        judge_demo_active=judge_demo_active,
        judge_demo_configured=bool(settings.judge_demo_enabled),
        judge_demo_profile_name=settings.judge_demo_profile_name if settings.judge_demo_enabled else None,
        judge_demo_event_name=settings.judge_demo_event_name if settings.judge_demo_enabled else None,
        judge_demo_expires_at=judge_demo_exp,
        judge_demo_status_reason=judge_demo_reason,
        offline_policy_notice=(
            f"Trial permits up to {settings.trial_offline_grace_seconds // 60} minutes of offline continuity per check-in; "
            "unlimited offline trial operation is disabled."
        ),
        security_boundary_notice=(
            "Public source code allows local inspection; meaningful licensing boundaries are enforced by the "
            "server-side licensing authority and Ed25519 signature verification."
        ),
        educational_disclaimer=EDUCATIONAL_DISCLAIMER,
    )


async def start_or_resume_trial(
    db: AsyncSession, settings: Settings, *, ip_hint: str | None = None
) -> EntitlementStatusResponse:
    trial = await get_or_create_trial(db, settings)
    now = _utc_now()
    if trial.consumed_seconds >= trial.allowance_seconds or trial.status == "EXPIRED":
        trial.status = "EXPIRED"
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={
                "code": "trial_expired",
                "message": "Your 10-hour trial allowance has been fully used. Activate a license key to continue.",
            },
        )
    if trial.status == "NOT_STARTED":
        trial.started_at = now
        event_type = "trial_started"
    else:
        event_type = "trial_resumed"
    trial.status = "ACTIVE"
    trial.last_heartbeat_at = now
    trial.paused_at = None
    await log_audit_event(
        db,
        event_type=event_type,
        installation_id=trial.installation_id,
        detail=f"Trial {event_type}; remaining={trial.allowance_seconds - trial.consumed_seconds:.1f}s.",
        ip_hint=ip_hint,
    )
    await db.commit()
    return await get_entitlement_status(db, settings)


async def pause_trial(
    db: AsyncSession, settings: Settings, *, ip_hint: str | None = None
) -> EntitlementStatusResponse:
    trial = await get_or_create_trial(db, settings)
    now = _utc_now()
    if trial.status == "ACTIVE":
        if trial.last_heartbeat_at is not None:
            last = _as_utc(trial.last_heartbeat_at)
            assert last is not None
            delta = min(MAX_HEARTBEAT_STEP_SECONDS, max(0.0, (now - last).total_seconds()))
            trial.consumed_seconds = min(
                float(trial.allowance_seconds), float(trial.consumed_seconds) + delta
            )
        trial.last_heartbeat_at = now
        trial.paused_at = now
        if trial.consumed_seconds >= trial.allowance_seconds:
            trial.status = "EXPIRED"
            trial.expired_at = now
            ev = "trial_expired"
        else:
            trial.status = "PAUSED"
            ev = "trial_paused"
        await log_audit_event(
            db,
            event_type=ev,
            installation_id=trial.installation_id,
            detail=f"Trial {ev} with {trial.consumed_seconds:.1f}s consumed.",
            ip_hint=ip_hint,
        )
        await db.commit()
    return await get_entitlement_status(db, settings)


async def record_trial_heartbeat(
    db: AsyncSession,
    settings: Settings,
    *,
    reported_seconds: float | None = None,
    ip_hint: str | None = None,
) -> EntitlementStatusResponse:
    trial = await get_or_create_trial(db, settings)
    now = _utc_now()

    if trial.status == "EXPIRED" or trial.consumed_seconds >= trial.allowance_seconds:
        trial.status = "EXPIRED"
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={
                "code": "trial_expired",
                "message": "10-hour trial allowance has expired.",
            },
        )

    if trial.status != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "trial_not_active",
                "message": f"Cannot record heartbeat while trial state is '{trial.status}'.",
            },
        )

    if reported_seconds is not None:
        if reported_seconds < 0 or reported_seconds > IMPLAUSIBLE_HEARTBEAT_SECONDS:
            await log_audit_event(
                db,
                event_type="trial_implausible_heartbeat",
                installation_id=trial.installation_id,
                detail=f"Rejected implausible heartbeat delta: {reported_seconds}s.",
                ip_hint=ip_hint,
            )
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "implausible_heartbeat",
                    "message": (
                        f"Implausible heartbeat interval ({reported_seconds}s); "
                        f"must be between 0 and {int(IMPLAUSIBLE_HEARTBEAT_SECONDS)}s."
                    ),
                },
            )
        delta = min(MAX_HEARTBEAT_STEP_SECONDS, float(reported_seconds))
    else:
        last = _as_utc(trial.last_heartbeat_at) or now
        delta = min(MAX_HEARTBEAT_STEP_SECONDS, max(0.0, (now - last).total_seconds()))

    trial.consumed_seconds = min(
        float(trial.allowance_seconds), round(float(trial.consumed_seconds) + delta, 3)
    )
    trial.last_heartbeat_at = now
    if trial.consumed_seconds >= trial.allowance_seconds:
        trial.status = "EXPIRED"
        trial.expired_at = now
        await log_audit_event(
            db,
            event_type="trial_expired",
            installation_id=trial.installation_id,
            detail="Cumulative 10-hour trial allowance reached 0 remaining seconds.",
            ip_hint=ip_hint,
        )
    else:
        await log_audit_event(
            db,
            event_type="trial_heartbeat",
            installation_id=trial.installation_id,
            detail=f"Recorded {delta:.2f}s trial usage (total {trial.consumed_seconds:.2f}s).",
            ip_hint=ip_hint,
        )
    await db.commit()
    return await get_entitlement_status(db, settings)


async def activate_license_key(
    db: AsyncSession,
    settings: Settings,
    *,
    raw_key: str,
    device_id: str | None = None,
    device_label: str | None = None,
    ip_hint: str | None = None,
) -> EntitlementStatusResponse:
    effective_device_id = resolve_device_id(settings, device_id)
    rate_bucket = f"{ip_hint or 'local'}:{effective_device_id}"
    check_and_record_activation_rate_limit(settings, rate_bucket)

    norm = normalize_activation_key(raw_key)
    if len(norm) < 12:
        await log_audit_event(
            db,
            event_type="activation_failed",
            installation_id=effective_device_id,
            detail="Malformed or too-short activation key rejected.",
            ip_hint=ip_hint,
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "invalid_key", "message": "Invalid activation key format."},
        )

    key_hash = hash_activation_key(raw_key, settings.license_key_pepper)
    res = await db.execute(select(IssuedLicense).where(IssuedLicense.key_hash == key_hash))
    lic = res.scalar_one_or_none()
    if lic is None:
        await log_audit_event(
            db,
            event_type="activation_failed",
            installation_id=effective_device_id,
            detail="Activation attempted with unknown key.",
            ip_hint=ip_hint,
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "invalid_key", "message": "Invalid activation key."},
        )

    now = _utc_now()
    if lic.status == "revoked":
        await log_audit_event(
            db,
            event_type="activation_failed",
            installation_id=effective_device_id,
            license_id=lic.id,
            detail="Activation rejected: key has been revoked.",
            ip_hint=ip_hint,
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "revoked_key",
                "message": "This activation key has been revoked by the administrator.",
            },
        )

    exp_at = _as_utc(lic.expires_at)
    if exp_at is not None and now >= exp_at:
        await log_audit_event(
            db,
            event_type="activation_failed",
            installation_id=effective_device_id,
            license_id=lic.id,
            detail=f"Activation rejected: key expired on {exp_at.isoformat()}.",
            ip_hint=ip_hint,
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "expired_key",
                "message": f"This activation key expired on {exp_at.date().isoformat()}.",
            },
        )

    # Check existing binding for THIS device
    existing_res = await db.execute(
        select(LicenseActivation).where(
            LicenseActivation.license_id == lic.id,
            LicenseActivation.installation_id == effective_device_id,
            LicenseActivation.active.is_(True),
        )
    )
    existing_on_device = existing_res.scalar_one_or_none()

    if existing_on_device is None:
        active_count = await _count_active_devices(db, lic.id)
        if active_count >= lic.max_devices:
            await log_audit_event(
                db,
                event_type="activation_failed",
                installation_id=effective_device_id,
                license_id=lic.id,
                detail=f"Device limit reached ({active_count}/{lic.max_devices}).",
                ip_hint=ip_hint,
            )
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "device_limit_reached",
                    "message": (
                        f"Device limit reached ({active_count}/{lic.max_devices} device(s) active). "
                        "Deactivate an existing device before transferring this key."
                    ),
                },
            )
        db.add(
            LicenseActivation(
                license_id=lic.id,
                installation_id=effective_device_id,
                device_label=device_label.strip() if device_label else "Local Workstation",
                active=True,
            )
        )

    trial = await get_or_create_trial(db, settings)
    trial.active_license_id = lic.id
    if effective_device_id == trial.installation_id:
        trial.status = "ACTIVATED"

    await log_audit_event(
        db,
        event_type="activation_succeeded",
        installation_id=effective_device_id,
        license_id=lic.id,
        detail=f"Activated plan '{lic.plan_name}' ({lic.key_hint}) on device {effective_device_id}.",
        ip_hint=ip_hint,
    )
    await db.commit()
    return await get_entitlement_status(db, settings, device_id=effective_device_id)


async def deactivate_license_on_device(
    db: AsyncSession,
    settings: Settings,
    *,
    device_id: str | None = None,
    ip_hint: str | None = None,
) -> EntitlementStatusResponse:
    """Release an activation slot cleanly without resetting underlying cumulative trial usage."""
    effective_device_id = resolve_device_id(settings, device_id)
    now = _utc_now()
    activation, lic = await _find_active_device_binding(db, effective_device_id)
    if activation is None or lic is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "no_active_license",
                "message": "No active license binding exists on this device.",
            },
        )
    activation.active = False
    activation.deactivated_at = now

    trial = await get_or_create_trial(db, settings)
    if effective_device_id == trial.installation_id:
        trial.active_license_id = None
        trial.status = (
            "EXPIRED"
            if trial.consumed_seconds >= trial.allowance_seconds
            else ("PAUSED" if trial.consumed_seconds > 0 else "NOT_STARTED")
        )

    await log_audit_event(
        db,
        event_type="license_deactivated",
        installation_id=effective_device_id,
        license_id=lic.id,
        detail=f"Deactivated license {lic.key_hint} on device {effective_device_id}; underlying trial preserved.",
        ip_hint=ip_hint,
    )
    await db.commit()
    return await get_entitlement_status(db, settings, device_id=effective_device_id)


def verify_admin_secret(settings: Settings, provided_token: str | None) -> None:
    expected = (settings.license_admin_token or "").strip()
    if not expected or expected == "replace-with-random-secret-before-enabling-admin-api":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="HTTP license administration is disabled because LICENSE_ADMIN_TOKEN is not configured.",
        )
    if not provided_token or not hmac.compare_digest(provided_token.strip(), expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized administrator credentials.",
        )


async def admin_issue_license(
    db: AsyncSession,
    settings: Settings,
    payload: AdminLicenseIssueRequest,
    *,
    ip_hint: str | None = None,
) -> AdminLicenseIssueResponse:
    raw_key = generate_activation_key()
    key_hash = hash_activation_key(raw_key, settings.license_key_pepper)
    hint = format_activation_key_hint(raw_key)
    features = payload.authorized_features or list(ALL_APP_FEATURES)
    now = _utc_now()
    expires_at = (
        now + timedelta(days=payload.expires_in_days)
        if payload.expires_in_days is not None
        else None
    )
    lic = IssuedLicense(
        key_hash=key_hash,
        key_hint=hint,
        plan_name=payload.plan_name.strip(),
        authorized_features=features,
        status="active",
        max_devices=payload.max_devices,
        expires_at=expires_at,
        notes=payload.notes,
    )
    db.add(lic)
    await db.flush()
    await log_audit_event(
        db,
        event_type="admin_license_issued",
        license_id=lic.id,
        detail=f"Issued license {hint} ({lic.plan_name}, max_devices={lic.max_devices}).",
        ip_hint=ip_hint,
    )
    await db.commit()
    await db.refresh(lic)
    return AdminLicenseIssueResponse(
        license=AdminIssuedLicenseRead(
            id=lic.id,
            key_hint=lic.key_hint,
            plan_name=lic.plan_name,
            authorized_features=list(lic.authorized_features),
            status=lic.status,
            max_devices=lic.max_devices,
            active_devices=0,
            expires_at=lic.expires_at,
            revoked_at=lic.revoked_at,
            notes=lic.notes,
            created_at=lic.created_at,
        ),
        activation_key_once=raw_key,
    )


async def admin_list_licenses(db: AsyncSession) -> list[AdminIssuedLicenseRead]:
    res = await db.execute(select(IssuedLicense).order_by(IssuedLicense.created_at.desc()))
    items: list[AdminIssuedLicenseRead] = []
    for lic in res.scalars().all():
        cnt = await _count_active_devices(db, lic.id)
        items.append(
            AdminIssuedLicenseRead(
                id=lic.id,
                key_hint=lic.key_hint,
                plan_name=lic.plan_name,
                authorized_features=list(lic.authorized_features or []),
                status=lic.status,
                max_devices=lic.max_devices,
                active_devices=cnt,
                expires_at=lic.expires_at,
                revoked_at=lic.revoked_at,
                notes=lic.notes,
                created_at=lic.created_at,
            )
        )
    return items


async def admin_revoke_license(
    db: AsyncSession, license_id: str, *, ip_hint: str | None = None
) -> AdminIssuedLicenseRead:
    res = await db.execute(select(IssuedLicense).where(IssuedLicense.id == license_id))
    lic = res.scalar_one_or_none()
    if lic is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Issued license '{license_id}' was not found.",
        )
    now = _utc_now()
    lic.status = "revoked"
    lic.revoked_at = now
    act_res = await db.execute(
        select(LicenseActivation).where(
            LicenseActivation.license_id == lic.id,
            LicenseActivation.active.is_(True),
        )
    )
    for act in act_res.scalars().all():
        act.active = False
        act.deactivated_at = now

    await log_audit_event(
        db,
        event_type="admin_license_revoked",
        license_id=lic.id,
        detail=f"Administrator revoked license {lic.key_hint}.",
        ip_hint=ip_hint,
    )
    await db.commit()
    await db.refresh(lic)
    return AdminIssuedLicenseRead(
        id=lic.id,
        key_hint=lic.key_hint,
        plan_name=lic.plan_name,
        authorized_features=list(lic.authorized_features or []),
        status=lic.status,
        max_devices=lic.max_devices,
        active_devices=0,
        expires_at=lic.expires_at,
        revoked_at=lic.revoked_at,
        notes=lic.notes,
        created_at=lic.created_at,
    )


async def admin_list_audit_events(
    db: AsyncSession, limit: int = 50
) -> list[LicenseAuditEvent]:
    res = await db.execute(
        select(LicenseAuditEvent)
        .order_by(LicenseAuditEvent.created_at.desc())
        .limit(max(1, min(limit, 200)))
    )
    return list(res.scalars().all())
