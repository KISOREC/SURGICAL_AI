"""FastAPI authorization dependencies enforcing Ed25519 signature verification & central policy."""

from __future__ import annotations

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.licensing.crypto import EntitlementVerificationError, verify_entitlement_token
from app.licensing.db import get_license_db
from app.services import licensing_service


def require_feature(feature_key: str):
    """Return a FastAPI dependency that enforces server-side entitlement & Ed25519 verification."""

    async def _checker(
        request: Request,
        x_entitlement_token: str | None = Header(default=None),
        x_device_id: str | None = Header(default=None),
        settings: Settings = Depends(get_settings),
        lic_db: AsyncSession = Depends(get_license_db),
    ) -> None:
        if not settings.enforce_licensing:
            return

        ip_hint = request.client.host if request.client else None

        # If caller explicitly presents an entitlement token header, verify its Ed25519 signature
        if x_entitlement_token is not None:
            try:
                verify_entitlement_token(x_entitlement_token, settings)
            except EntitlementVerificationError as exc:
                await licensing_service.log_audit_event(
                    lic_db,
                    event_type="access_denied",
                    detail=f"Rejected forged/expired X-Entitlement-Token for '{feature_key}': {exc}",
                    ip_hint=ip_hint,
                )
                await lic_db.commit()
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail={
                        "code": "invalid_entitlement_signature",
                        "message": f"Entitlement signature verification failed: {exc}",
                    },
                ) from exc

        entitlement = await licensing_service.get_entitlement_status(
            lic_db, settings, device_id=x_device_id
        )

        # Verify our authoritative signed token with the public key as well
        try:
            claims = verify_entitlement_token(entitlement.entitlement_token, settings)
        except EntitlementVerificationError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "code": "invalid_entitlement_signature",
                    "message": str(exc),
                },
            ) from exc

        if feature_key not in claims.get("features", []):
            state = entitlement.state
            if state == "EXPIRED":
                msg = (
                    "Your 10-hour trial allowance has expired. Activate a license key on the "
                    "Access screen to unlock this operation. Your saved videos and study notes remain accessible."
                )
            elif state in ("NOT_STARTED", "PAUSED"):
                msg = (
                    f"Trial access is currently '{state}'. Start or resume your 10-hour trial or "
                    "activate a license key to use this feature."
                )
            else:
                msg = (
                    f"Feature '{feature_key}' requires an Activated license key."
                )

            await licensing_service.log_audit_event(
                lic_db,
                event_type="access_denied",
                installation_id=entitlement.installation_id,
                detail=f"Blocked '{feature_key}' in state '{state}'.",
                ip_hint=ip_hint,
            )
            await lic_db.commit()
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "code": "entitlement_required",
                    "feature": feature_key,
                    "state": state,
                    "message": msg,
                },
            )

    return _checker


async def require_admin(
    x_admin_token: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> None:
    licensing_service.verify_admin_secret(settings, x_admin_token)
