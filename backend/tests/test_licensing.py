"""Security, licensing, 10-hour trial, Ed25519 signature, and full post-licensing E2E tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess
import sys
import tempfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings, get_settings  # noqa: E402
from app.database.session import Base, get_db  # noqa: E402
from app.licensing.crypto import (  # noqa: E402
    EntitlementVerificationError,
    hash_activation_key,
    verify_entitlement_token,
)
from app.licensing.db import (  # noqa: E402
    dispose_all_license_engines,
    ensure_license_db_initialized,
    get_license_session_factory,
)
from app.models.licensing import IssuedLicense  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services import licensing_service  # noqa: E402
from app.video_processing.ffmpeg_service import resolve_ffmpeg_bin  # noqa: E402

ADMIN_TEST_SECRET = "ephemeral-test-admin-secret-019283"


def _make_settings(tmp_path: Path, *, allowance: int = 36000) -> Settings:
    return Settings(
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'app.db').as_posix()}",
        storage_root=str(tmp_path / "storage"),
        models_root=str(tmp_path / "models"),
        license_database_url=f"sqlite+aiosqlite:///{(tmp_path / 'licensing.db').as_posix()}",
        license_signing_private_key_path=str(tmp_path / "priv.pem"),
        license_public_key_path=str(tmp_path / "pub.pem"),
        license_key_pepper="test-pepper-only",
        license_admin_token=ADMIN_TEST_SECRET,
        trial_allowance_seconds=allowance,
        trial_offline_grace_seconds=900,
        enforce_licensing=True,
        activation_rate_limit_max_attempts=5,
        activation_rate_limit_window_seconds=60,
        debug=False,
    )


async def _build_app_client(settings: Settings):
    settings.ensure_storage_dirs()
    engine = create_async_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
    )
    session_factory = async_sessionmaker(
        bind=engine, class_=AsyncSession, expire_on_commit=False
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await ensure_license_db_initialized(settings)

    app = create_app()

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: settings
    client = AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver")
    return client, engine


@pytest_asyncio.fixture
async def licensed_env():
    licensing_service.reset_rate_limiter()
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        settings = _make_settings(tmp_path, allowance=36000)
        client, engine = await _build_app_client(settings)
        try:
            yield client, settings, tmp_path, engine
        finally:
            await client.aclose()
            await engine.dispose()
            await dispose_all_license_engines()
            licensing_service.reset_rate_limiter()


@pytest.mark.asyncio
async def test_trial_lifecycle_accumulation_implausibility_expiry_and_restart_persistence(
    licensed_env,
) -> None:
    client, settings, tmp_path, engine = licensed_env

    # 1. Initial state: NOT_STARTED; public health works, protected endpoints blocked (402)
    st0 = (await client.get("/api/v1/licensing/status")).json()
    assert st0["state"] == "NOT_STARTED"
    assert st0["trial_allowance_seconds"] == 36000
    assert st0["trial_remaining_seconds"] == 36000

    blocked = await client.post("/api/v1/simulation/sessions", json={"title": "Blocked Before Trial"})
    assert blocked.status_code == 402
    assert blocked.json()["detail"]["code"] == "entitlement_required"

    # Public saved library reads stay accessible even before starting trial
    assert (await client.get("/api/v1/videos")).status_code == 200
    assert (await client.get("/api/v1/health")).status_code == 200

    # 2. Start trial -> ACTIVE
    st1 = (await client.post("/api/v1/licensing/trial/start")).json()
    assert st1["state"] == "ACTIVE"
    claims = verify_entitlement_token(st1["entitlement_token"], settings)
    assert claims["state"] == "ACTIVE"

    # 3. Record valid heartbeats -> remaining shrinks accurately
    hb = (await client.post("/api/v1/licensing/trial/heartbeat", json={"reported_seconds": 60.0})).json()
    assert hb["trial_consumed_seconds"] == 60.0
    assert hb["trial_remaining_seconds"] == 35940.0

    # Implausible negative or huge heartbeat rejected and logged in audit trail
    bad_neg = await client.post("/api/v1/licensing/trial/heartbeat", json={"reported_seconds": -5.0})
    assert bad_neg.status_code == 400
    assert bad_neg.json()["detail"]["code"] == "implausible_heartbeat"

    bad_huge = await client.post("/api/v1/licensing/trial/heartbeat", json={"reported_seconds": 5000.0})
    assert bad_huge.status_code == 400

    # 4. Pause & resume trial
    paused = (await client.post("/api/v1/licensing/trial/pause")).json()
    assert paused["state"] == "PAUSED"
    # While paused, protected operations are blocked
    blocked_paused = await client.post("/api/v1/simulation/sessions", json={"title": "Paused Check"})
    assert blocked_paused.status_code == 402

    resumed = (await client.post("/api/v1/licensing/trial/start")).json()
    assert resumed["state"] == "ACTIVE"
    assert resumed["trial_consumed_seconds"] >= 60.0

    # 5. Restart persistence: spin up a brand new app/client against same storage/licensing DB
    await client.aclose()
    await engine.dispose()
    await dispose_all_license_engines()

    # Keep a short-allowance expiry check in a fresh short-trial workspace and verify persisted state first
    client2, engine2 = await _build_app_client(settings)
    try:
        st_restart = (await client2.get("/api/v1/licensing/status")).json()
        assert st_restart["state"] == "ACTIVE"
        assert st_restart["trial_consumed_seconds"] >= 60.0
    finally:
        await client2.aclose()
        await engine2.dispose()
        await dispose_all_license_engines()

    # 6. Exact exhaustion -> EXPIRED blocks protected ops & refuses restart, preserves existing user data
    with tempfile.TemporaryDirectory() as td_exp:
        exp_settings = _make_settings(Path(td_exp), allowance=100)
        c_exp, e_exp = await _build_app_client(exp_settings)
        try:
            await c_exp.post("/api/v1/licensing/trial/start")
            await c_exp.post("/api/v1/licensing/trial/heartbeat", json={"reported_seconds": 60.0})
            done_exp = await c_exp.post("/api/v1/licensing/trial/heartbeat", json={"reported_seconds": 50.0})
            assert done_exp.status_code == 200
            d_json = done_exp.json()
            assert d_json["state"] == "EXPIRED"
            assert d_json["trial_remaining_seconds"] == 0.0

            # Restarting trial is blocked; protected creation blocked; existing reads allowed
            assert (await c_exp.post("/api/v1/licensing/trial/start")).status_code == 402
            assert (await c_exp.post("/api/v1/simulation/sessions", json={"title": "After Expiry"})).status_code == 402
            assert (await c_exp.get("/api/v1/videos")).status_code == 200
            assert (await c_exp.get("/api/v1/simulation/sessions")).status_code == 200
        finally:
            await c_exp.aclose()
            await e_exp.dispose()
            await dispose_all_license_engines()


@pytest.mark.asyncio
async def test_activation_security_admin_device_limits_rate_limit_and_signatures(
    licensed_env,
) -> None:
    client, settings, _tmp_path, _engine = licensed_env

    # 1. Admin endpoints require valid X-Admin-Token
    assert (await client.get("/api/v1/licensing/admin/licenses")).status_code == 401
    assert (
        await client.post(
            "/api/v1/licensing/admin/licenses",
            headers={"X-Admin-Token": "wrong-secret"},
            json={"plan_name": "educator_pro"},
        )
    ).status_code == 401

    # 2. Admin issues a single-device license key; DB stores hash only
    issue_res = await client.post(
        "/api/v1/licensing/admin/licenses",
        headers={"X-Admin-Token": ADMIN_TEST_SECRET},
        json={"plan_name": "educator_pro", "max_devices": 1, "expires_in_days": 30},
    )
    assert issue_res.status_code == 200, issue_res.text
    issued = issue_res.json()
    raw_key = issued["activation_key_once"]
    lic_id = issued["license"]["id"]

    # Confirm raw key does NOT appear anywhere in license list response
    listed = (
        await client.get(
            "/api/v1/licensing/admin/licenses",
            headers={"X-Admin-Token": ADMIN_TEST_SECRET},
        )
    ).json()
    assert len(listed) == 1
    assert raw_key not in str(listed)

    # 3. Valid activation succeeds & signs Ed25519 entitlement token
    act_ok = await client.post(
        "/api/v1/licensing/activate",
        headers={"X-Device-Id": "device-alpha-001"},
        json={"activation_key": raw_key, "device_label": "Primary Lab PC"},
    )
    assert act_ok.status_code == 200, act_ok.text
    act_data = act_ok.json()
    assert act_data["state"] == "ACTIVATED"
    assert act_data["license_active"] is True
    assert "combined_mp4_export" in act_data["authorized_features"]

    # Idempotent reactivation on same device succeeds
    re_same = await client.post(
        "/api/v1/licensing/activate",
        headers={"X-Device-Id": "device-alpha-001"},
        json={"activation_key": raw_key},
    )
    assert re_same.status_code == 200

    # Device limit enforced on second distinct device (409)
    dev_limit = await client.post(
        "/api/v1/licensing/activate",
        headers={"X-Device-Id": "device-beta-002"},
        json={"activation_key": raw_key},
    )
    assert dev_limit.status_code == 409
    assert dev_limit.json()["detail"]["code"] == "device_limit_reached"

    # Deactivating device 1 releases slot so device 2 can activate
    deact = await client.post(
        "/api/v1/licensing/deactivate",
        headers={"X-Device-Id": "device-alpha-001"},
        json={},
    )
    assert deact.status_code == 200
    assert deact.json()["license_active"] is False

    act_dev2 = await client.post(
        "/api/v1/licensing/activate",
        headers={"X-Device-Id": "device-beta-002"},
        json={"activation_key": raw_key, "device_label": "Secondary Sim Laptop"},
    )
    assert act_dev2.status_code == 200 and act_dev2.json()["license_active"] is True

    # 4. Revoke license -> status revokes immediately & key activation returns 403
    rev_res = await client.post(
        f"/api/v1/licensing/admin/licenses/{lic_id}/revoke",
        headers={"X-Admin-Token": ADMIN_TEST_SECRET},
    )
    assert rev_res.status_code == 200 and rev_res.json()["status"] == "revoked"
    st_rev = (
        await client.get(
            "/api/v1/licensing/status",
            headers={"X-Device-Id": "device-beta-002"},
        )
    ).json()
    assert st_rev["license_active"] is False

    act_revoked = await client.post(
        "/api/v1/licensing/activate",
        headers={"X-Device-Id": "device-gamma-003"},
        json={"activation_key": raw_key},
    )
    assert act_revoked.status_code == 403
    assert act_revoked.json()["detail"]["code"] == "revoked_key"

    # 5. Expired license rejected (403)
    exp_key = "SURG-EXPD-TEST-KEY1-9999"
    _eng, fac = get_license_session_factory(settings)
    async with fac() as ldb:
        ldb.add(
            IssuedLicense(
                key_hash=hash_activation_key(exp_key, settings.license_key_pepper),
                key_hint="****-9999",
                plan_name="educator_pro",
                authorized_features=["video_upload"],
                status="active",
                max_devices=1,
                expires_at=datetime.now(timezone.utc) - timedelta(days=1),
            )
        )
        await ldb.commit()
    act_exp = await client.post(
        "/api/v1/licensing/activate",
        headers={"X-Device-Id": "device-gamma-003"},
        json={"activation_key": exp_key},
    )
    assert act_exp.status_code == 403
    assert act_exp.json()["detail"]["code"] == "expired_key"

    # 6. Invalid key & brute-force rate limit (5 attempts allowed, 6th returns 429)
    licensing_service.reset_rate_limiter()
    for i in range(5):
        bad = await client.post(
            "/api/v1/licensing/activate",
            headers={"X-Device-Id": "device-brute-999"},
            json={"activation_key": f"SURG-FAKE-KEY0-000{i}-ZZZZ"},
        )
        assert bad.status_code == 404
    limited = await client.post(
        "/api/v1/licensing/activate",
        headers={"X-Device-Id": "device-brute-999"},
        json={"activation_key": "SURG-FAKE-KEY0-0009-ZZZZ"},
    )
    assert limited.status_code == 429

    # 7. Forged / wrong-key / offline-expired Ed25519 entitlement token rejected
    forged_payload = act_data["entitlement_token"].split(".")
    tampered = f"{forged_payload[0]}.{forged_payload[1]}.AAAA{'A' * 82}"
    with pytest.raises(EntitlementVerificationError):
        verify_entitlement_token(tampered, settings)

    # Check offline expiry rejection directly
    with pytest.raises(EntitlementVerificationError):
        verify_entitlement_token(
            act_data["entitlement_token"],
            settings,
            now_utc=datetime.now(timezone.utc) + timedelta(days=3650),
        )

    # Reject forged X-Entitlement-Token on API call
    await client.post("/api/v1/licensing/trial/start")
    forged_api = await client.post(
        "/api/v1/simulation/sessions",
        headers={"X-Entitlement-Token": tampered},
        json={"title": "Forged Token Test"},
    )
    assert forged_api.status_code == 401

    # Audit events captured everything
    audits = (
        await client.get(
            "/api/v1/licensing/admin/events",
            headers={"X-Admin-Token": ADMIN_TEST_SECRET},
        )
    ).json()
    ev_types = {e["event_type"] for e in audits}
    assert "admin_license_issued" in ev_types
    assert "activation_succeeded" in ev_types
    assert "admin_license_revoked" in ev_types
    assert "access_denied" in ev_types


@pytest.mark.asyncio
async def test_full_upload_to_live_simulation_to_combined_export_with_licensing(
    licensed_env,
) -> None:
    """Verify full Milestone 7.1 workflow across Trial restrictions AND Activated unlock."""
    client, settings, tmp_path, _engine = licensed_env
    ffmpeg_bin = resolve_ffmpeg_bin(settings)
    assert ffmpeg_bin is not None

    # 1. Start Trial -> Trial features allowed, Activated-only combined MP4 export gated (402)
    await client.post("/api/v1/licensing/trial/start")

    sample_mp4 = tmp_path / "m71_licensed.mp4"
    subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc=duration=3:size=320x240:rate=10",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(sample_mp4),
        ],
        check=True,
        capture_output=True,
    )
    up = await client.post(
        "/api/v1/videos/upload",
        data={"title": "Licensed Workflow Video"},
        files={"file": ("clip.mp4", sample_mp4.read_bytes(), "video/mp4")},
    )
    assert up.status_code == 201, up.text
    vid_id = up.json()["id"]

    # Generate lesson & Q&A in Trial
    les = await client.post(
        f"/api/v1/videos/{vid_id}/lesson/generate",
        json={"synthesize_audio": False, "use_ollama": False},
    )
    assert les.status_code == 200
    qa = await client.post(
        f"/api/v1/videos/{vid_id}/ask",
        json={"question": "What is the Critical View of Safety?", "timestamp": 1.0, "use_ollama": False},
    )
    assert qa.status_code == 200

    # Live simulation session, narration & recording in Trial
    sim = (
        await client.post(
            "/api/v1/simulation/sessions",
            json={"title": "Licensed Sim", "simulation_type": "box_trainer"},
        )
    ).json()
    sid = sim["id"]
    assert (await client.post(f"/api/v1/simulation/sessions/{sid}/start")).status_code == 200
    assert (
        await client.post(
            f"/api/v1/simulation/sessions/{sid}/narration",
            json={"curriculum_stage": "preparation", "start_timestamp": 0.2, "synthesize_audio": True},
        )
    ).status_code == 201
    assert (await client.post(f"/api/v1/simulation/sessions/{sid}/stop")).status_code == 200

    sim_webm = tmp_path / "sim.webm"
    subprocess.run(
        [ffmpeg_bin, "-y", "-f", "lavfi", "-i", "color=c=blue:s=320x240:d=3", "-c:v", "libvpx", str(sim_webm)],
        check=True,
        capture_output=True,
    )
    rec = await client.post(
        f"/api/v1/simulation/sessions/{sid}/recording",
        files={"file": ("sim.webm", sim_webm.read_bytes(), "video/webm")},
    )
    assert rec.status_code == 201
    rec_vid = rec.json()["video_id"]

    # Captions (.vtt) work in Trial, but combined_mp4_export & custom knowledge ingestion require Activated license
    assert (await client.get(f"/api/v1/simulation/sessions/{sid}/captions.vtt")).status_code == 200
    gated_export = await client.get(f"/api/v1/simulation/sessions/{sid}/export-combined")
    assert gated_export.status_code == 402

    # 2. Issue & Activate License Key -> unlocks Combined MP4 Export & completes workflow
    issue = (
        await client.post(
            "/api/v1/licensing/admin/licenses",
            headers={"X-Admin-Token": ADMIN_TEST_SECRET},
            json={"plan_name": "educator_pro", "max_devices": 2},
        )
    ).json()
    act = await client.post(
        "/api/v1/licensing/activate",
        json={"activation_key": issue["activation_key_once"]},
    )
    assert act.status_code == 200 and act.json()["state"] == "ACTIVATED"

    exp_ok = await client.get(f"/api/v1/simulation/sessions/{sid}/export-combined")
    assert exp_ok.status_code == 200 and len(exp_ok.content) > 1000

    # Clean up test artifacts
    assert (await client.delete(f"/api/v1/simulation/sessions/{sid}")).status_code == 204
    assert (await client.delete(f"/api/v1/videos/{rec_vid}")).status_code == 204
    assert (await client.delete(f"/api/v1/videos/{vid_id}")).status_code == 204


@pytest.mark.asyncio
async def test_judge_demo_profile_expiry_and_dashboard_summary(tmp_path: Path) -> None:
    """Verify owner-configured Judge Demo authorization, expiry fallback, admin isolation, and real dashboard counts."""
    future_iso = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    settings = _make_settings(tmp_path)
    settings.judge_demo_enabled = True
    settings.judge_demo_profile_name = "Competition Judge Demonstration"
    settings.judge_demo_event_name = "Surgical AI Demo Finals"
    settings.judge_demo_expires_at = future_iso
    settings.ensure_storage_dirs()

    await ensure_license_db_initialized(settings)
    engine = create_async_engine(settings.database_url, connect_args={"check_same_thread": False})
    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    app = create_app()

    async def override_get_db():
        async with session_factory() as s:
            yield s

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: settings

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://judge") as client:
            # 1. Valid active Judge Demo authorization
            st = await client.get("/api/v1/licensing/status")
            assert st.status_code == 200
            data = st.json()
            assert data["state"] == "JUDGE_DEMO"
            assert data["judge_demo_active"] is True
            assert data["judge_demo_configured"] is True
            assert "combined_mp4_export" in data["authorized_features"]

            # Ed25519 signature carries demo=True claim and never exposes admin access
            claims = verify_entitlement_token(data["entitlement_token"], settings)
            assert claims["demo"] is True and claims["state"] == "JUDGE_DEMO"
            assert (await client.get("/api/v1/licensing/admin/licenses")).status_code == 401

            # Trial counters remain untouched (0 consumed, NOT_STARTED underneath)
            assert data["trial_consumed_seconds"] == 0.0

            # Gated upload & simulation creation succeed cleanly in Judge Demo mode
            sim = await client.post(
                "/api/v1/simulation/sessions",
                json={"title": "Judge Demo Sim", "simulation_type": "box_trainer"},
            )
            assert sim.status_code == 201

            # Dashboard summary reflects actual DB records (zero fake stats)
            dash = await client.get("/api/v1/dashboard/summary")
            assert dash.status_code == 200
            dd = dash.json()
            assert dd["uploaded_videos_count"] == 0
            assert dd["simulation_sessions_count"] == 1
            assert dd["system_capabilities"]["phase_model_ready"] is False

            # 2. Expired Judge Demo window falls back cleanly to normal licensing (NOT_STARTED)
            settings.judge_demo_expires_at = (
                datetime.now(timezone.utc) - timedelta(hours=1)
            ).isoformat()
            expired_st = (await client.get("/api/v1/licensing/status")).json()
            assert expired_st["judge_demo_active"] is False
            assert expired_st["state"] == "NOT_STARTED"
            assert "expired" in (expired_st["judge_demo_status_reason"] or "").lower()

            # Gated simulation creation is now blocked by normal licensing (HTTP 402)
            blocked_sim = await client.post(
                "/api/v1/simulation/sessions",
                json={"title": "Blocked After Demo Expiry"},
            )
            assert blocked_sim.status_code == 402

            # 3. Disabled Judge Demo preserves standard licensing behavior
            settings.judge_demo_enabled = False
            settings.judge_demo_expires_at = None
            normal_st = (await client.get("/api/v1/licensing/status")).json()
            assert normal_st["judge_demo_active"] is False
            assert normal_st["judge_demo_configured"] is False
            assert normal_st["state"] == "NOT_STARTED"
    finally:
        await engine.dispose()
        await dispose_all_license_engines()
