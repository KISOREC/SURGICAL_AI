"""REST API endpoints for trial lifecycle, key activation, deactivation, and authenticated admin operations."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.licensing.db import get_license_db
from app.licensing.dependencies import require_admin
from app.schemas.licensing import (
    ActivateLicenseRequest,
    AdminIssuedLicenseRead,
    AdminLicenseIssueRequest,
    AdminLicenseIssueResponse,
    DeactivateLicenseRequest,
    EntitlementStatusResponse,
    LicenseAuditEventRead,
    TrialHeartbeatRequest,
)
from app.services import licensing_service

router = APIRouter(prefix="/licensing", tags=["licensing"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("/status", response_model=EntitlementStatusResponse)
async def get_licensing_status(
    x_device_id: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    lic_db: AsyncSession = Depends(get_license_db),
) -> EntitlementStatusResponse:
    """Return current server-side trial/license status, feature policy matrix, and signed Ed25519 token."""
    return await licensing_service.get_entitlement_status(
        lic_db, settings, device_id=x_device_id
    )


@router.post("/trial/start", response_model=EntitlementStatusResponse)
async def start_or_resume_trial(
    request: Request,
    settings: Settings = Depends(get_settings),
    lic_db: AsyncSession = Depends(get_license_db),
) -> EntitlementStatusResponse:
    """Start or resume the 10-hour cumulative trial."""
    return await licensing_service.start_or_resume_trial(
        lic_db, settings, ip_hint=_client_ip(request)
    )


@router.post("/trial/pause", response_model=EntitlementStatusResponse)
async def pause_trial(
    request: Request,
    settings: Settings = Depends(get_settings),
    lic_db: AsyncSession = Depends(get_license_db),
) -> EntitlementStatusResponse:
    """Pause the trial so closed or idle time does not consume remaining allowance."""
    return await licensing_service.pause_trial(
        lic_db, settings, ip_hint=_client_ip(request)
    )


@router.post("/trial/heartbeat", response_model=EntitlementStatusResponse)
async def trial_heartbeat(
    request: Request,
    payload: TrialHeartbeatRequest | None = None,
    settings: Settings = Depends(get_settings),
    lic_db: AsyncSession = Depends(get_license_db),
) -> EntitlementStatusResponse:
    """Report active usage heartbeat; server validates plausibility and computes remaining allowance."""
    reported = payload.reported_seconds if payload is not None else None
    return await licensing_service.record_trial_heartbeat(
        lic_db, settings, reported_seconds=reported, ip_hint=_client_ip(request)
    )


@router.post("/activate", response_model=EntitlementStatusResponse)
async def activate_license(
    request: Request,
    payload: ActivateLicenseRequest,
    x_device_id: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    lic_db: AsyncSession = Depends(get_license_db),
) -> EntitlementStatusResponse:
    """Validate and activate a license key against server database with rate limiting."""
    return await licensing_service.activate_license_key(
        lic_db,
        settings,
        raw_key=payload.activation_key,
        device_id=x_device_id,
        device_label=payload.device_label,
        ip_hint=_client_ip(request),
    )


@router.post("/deactivate", response_model=EntitlementStatusResponse)
async def deactivate_license(
    request: Request,
    payload: DeactivateLicenseRequest | None = None,
    x_device_id: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    lic_db: AsyncSession = Depends(get_license_db),
) -> EntitlementStatusResponse:
    """Deactivate the active license on this device to free its device slot for transfer."""
    _unused = payload
    return await licensing_service.deactivate_license_on_device(
        lic_db,
        settings,
        device_id=x_device_id,
        ip_hint=_client_ip(request),
    )


@router.post(
    "/admin/licenses",
    response_model=AdminLicenseIssueResponse,
    dependencies=[Depends(require_admin)],
)
async def admin_issue_license(
    request: Request,
    payload: AdminLicenseIssueRequest,
    settings: Settings = Depends(get_settings),
    lic_db: AsyncSession = Depends(get_license_db),
) -> AdminLicenseIssueResponse:
    """Issue a new activation key (protected by X-Admin-Token)."""
    return await licensing_service.admin_issue_license(
        lic_db, settings, payload, ip_hint=_client_ip(request)
    )


@router.get(
    "/admin/licenses",
    response_model=list[AdminIssuedLicenseRead],
    dependencies=[Depends(require_admin)],
)
async def admin_list_licenses(
    lic_db: AsyncSession = Depends(get_license_db),
) -> list[AdminIssuedLicenseRead]:
    """List issued licenses and device usage counts (protected by X-Admin-Token)."""
    return await licensing_service.admin_list_licenses(lic_db)


@router.post(
    "/admin/licenses/{license_id}/revoke",
    response_model=AdminIssuedLicenseRead,
    dependencies=[Depends(require_admin)],
)
async def admin_revoke_license(
    license_id: str,
    request: Request,
    lic_db: AsyncSession = Depends(get_license_db),
) -> AdminIssuedLicenseRead:
    """Revoke an existing license immediately and deactivate all device bindings."""
    return await licensing_service.admin_revoke_license(
        lic_db, license_id, ip_hint=_client_ip(request)
    )


@router.get(
    "/admin/events",
    response_model=list[LicenseAuditEventRead],
    dependencies=[Depends(require_admin)],
)
async def admin_list_audit_events(
    limit: int = Query(default=50, ge=1, le=200),
    lic_db: AsyncSession = Depends(get_license_db),
) -> list[LicenseAuditEventRead]:
    """Inspect security, trial, and activation audit events (protected by X-Admin-Token)."""
    return await licensing_service.admin_list_audit_events(lic_db, limit=limit)
