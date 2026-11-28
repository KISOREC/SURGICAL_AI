"""Pydantic schemas for Surgical AI licensing, trial usage accounting, and admin APIs."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

TrialState = Literal["NOT_STARTED", "ACTIVE", "PAUSED", "EXPIRED", "ACTIVATED", "JUDGE_DEMO"]


class FeaturePolicyItem(BaseModel):
    key: str
    label: str
    tier: str
    description: str
    enabled: bool


class EntitlementStatusResponse(BaseModel):
    installation_id: str
    state: TrialState
    trial_allowance_seconds: int
    trial_consumed_seconds: float
    trial_remaining_seconds: float
    trial_offline_grace_seconds: int
    license_active: bool
    license_status: Optional[str] = None
    license_plan: Optional[str] = None
    license_key_hint: Optional[str] = None
    license_expires_at: Optional[datetime] = None
    active_devices: int = 0
    max_devices: Optional[int] = None
    authorized_features: list[str]
    feature_matrix: list[FeaturePolicyItem]
    entitlement_token: str
    public_key_pem: str
    judge_demo_active: bool = False
    judge_demo_configured: bool = False
    judge_demo_profile_name: Optional[str] = None
    judge_demo_event_name: Optional[str] = None
    judge_demo_expires_at: Optional[datetime] = None
    judge_demo_status_reason: Optional[str] = None
    offline_policy_notice: str
    security_boundary_notice: str
    educational_disclaimer: str


class TrialHeartbeatRequest(BaseModel):
    reported_seconds: Optional[float] = Field(default=None)


class ActivateLicenseRequest(BaseModel):
    activation_key: str = Field(..., min_length=6, max_length=128)
    device_label: Optional[str] = Field(default=None, max_length=120)


class DeactivateLicenseRequest(BaseModel):
    device_label: Optional[str] = Field(default=None, max_length=120)


class AdminLicenseIssueRequest(BaseModel):
    plan_name: str = Field(default="educator_pro", min_length=2, max_length=80)
    authorized_features: list[str] = Field(default_factory=list)
    max_devices: int = Field(default=1, ge=1, le=50)
    expires_in_days: Optional[int] = Field(default=365, ge=1, le=3650)
    notes: Optional[str] = Field(default=None, max_length=500)


class AdminIssuedLicenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    key_hint: str
    plan_name: str
    authorized_features: list[str]
    status: str
    max_devices: int
    active_devices: int = 0
    expires_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime


class AdminLicenseIssueResponse(BaseModel):
    license: AdminIssuedLicenseRead
    activation_key_once: str
    notice: str = (
        "Store this activation key securely now; only its keyed hash is saved on the server."
    )


class LicenseAuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_type: str
    installation_id: Optional[str] = None
    license_id: Optional[str] = None
    detail: str
    ip_hint: Optional[str] = None
    created_at: datetime
