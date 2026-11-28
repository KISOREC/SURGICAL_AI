"""Stage 7.2 Reliability, Resource Management, Fault Tolerance, and Edge-Case Tests."""

from __future__ import annotations

import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings, get_settings  # noqa: E402
from app.database.session import Base, get_db  # noqa: E402
from app.licensing.db import dispose_all_license_engines  # noqa: E402
from app.main import create_app  # noqa: E402
from app.video_processing import ffmpeg_service  # noqa: E402
from app.video_processing.ffmpeg_service import resolve_ffmpeg_bin, resolve_ffprobe_bin  # noqa: E402


def _make_synthetic_mp4(
    out_path: Path,
    duration_seconds: float,
    resolution: str = "640x360",
    with_audio: bool = False,
) -> Path:
    ffmpeg_bin = resolve_ffmpeg_bin(Settings())
    assert ffmpeg_bin, "FFmpeg is required for reliability tests."
    cmd = [
        ffmpeg_bin,
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"testsrc=size={resolution}:rate=12:duration={duration_seconds}",
    ]
    if with_audio:
        cmd.extend(["-f", "lavfi", "-i", f"sine=frequency=440:duration={duration_seconds}"])
    cmd.extend(["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p"])
    if with_audio:
        cmd.extend(["-c:a", "aac"])
    cmd.append(str(out_path))
    res = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=120)
    assert res.returncode == 0 and out_path.is_file(), f"FFmpeg failed: {res.stderr}"
    return out_path


def _sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


@pytest_asyncio.fixture
async def reliability_env():
    """Isolated client + settings factory for Stage 7.2 tests."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        test_settings = Settings(
            database_url=f"sqlite+aiosqlite:///{(tmp_path / 'reliability.db').as_posix()}",
            storage_root=str(tmp_path / "storage"),
            models_root=str(tmp_path / "models"),
            enforce_licensing=False,
            debug=False,
        )
        test_settings.ensure_storage_dirs()
        test_settings.models_phase_dir.mkdir(parents=True, exist_ok=True)

        engine = create_async_engine(
            test_settings.database_url,
            connect_args={"check_same_thread": False},
        )
        session_factory = async_sessionmaker(
            bind=engine, class_=AsyncSession, expire_on_commit=False
        )
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        app = create_app()

        async def override_get_db():
            async with session_factory() as session:
                yield session

        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_settings] = lambda: test_settings

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            yield client, test_settings, tmp_path

        await engine.dispose()
        await dispose_all_license_engines()


@pytest.mark.asyncio
async def test_longer_and_short_video_frame_caps_monotonic_and_note_preservation(
    reliability_env,
) -> None:
    """Verify longer (65s) frame capping at max_frames, monotonic PTS, short-clip fallback, and re-process note safety."""
    client, settings, tmp_path = reliability_env

    # 1. Longer 65s 720p synthetic MP4: request aggressive interval 0.5s with max_frames=60
    long_mp4 = _make_synthetic_mp4(tmp_path / "long_65s.mp4", duration_seconds=65.0, resolution="1280x720")
    up_long = await client.post(
        "/api/v1/videos/upload",
        data={"title": "Long Cholecystectomy Clip", "procedure_type": "laparoscopic_cholecystectomy"},
        files={"file": ("long_65s.mp4", long_mp4.read_bytes(), "video/mp4")},
    )
    assert up_long.status_code == 201
    long_id = up_long.json()["id"]

    # Add a manual note before re-processing with tight sampling
    note_res = await client.post(
        f"/api/v1/videos/{long_id}/events",
        json={
            "timestamp": 12.5,
            "event_type": "study_note",
            "title": "Critical View Check",
            "note": "Preserved user study bookmark across reprocess.",
        },
    )
    assert note_res.status_code == 201

    proc_res = await client.post(
        f"/api/v1/videos/{long_id}/process",
        json={"interval_seconds": 0.5, "max_frames": 60},
    )
    assert proc_res.status_code == 200
    proc_data = proc_res.json()
    assert 1 <= proc_data["extracted_frames_count"] <= 60
    assert proc_data["duration_seconds"] >= 64.0
    assert proc_data["width"] == 1280 and proc_data["height"] == 720

    frames_res = await client.get(f"/api/v1/videos/{long_id}/frames")
    assert frames_res.status_code == 200
    items = frames_res.json()["items"]
    assert 1 <= len(items) <= 60
    timestamps = [f["timestamp_seconds"] for f in items]
    assert timestamps == sorted(timestamps)

    # Thumbnail & spot frame image serve cleanly
    thumb_res = await client.get(f"/api/v1/videos/{long_id}/thumbnail")
    assert thumb_res.status_code == 200 and len(thumb_res.content) > 500
    first_frame_res = await client.get(f"/api/v1/videos/{long_id}/frames/{items[0]['id']}/image")
    assert first_frame_res.status_code == 200 and len(first_frame_res.content) > 500

    # Manual note must survive automated re-processing
    events_res = await client.get(f"/api/v1/videos/{long_id}/events")
    assert events_res.status_code == 200
    user_notes = [e for e in events_res.json()["items"] if e["verification_status"] == "user_note"]
    assert len(user_notes) == 1
    assert user_notes[0]["educational_explanation"] == "Preserved user study bookmark across reprocess."

    # 2. Short 2s clip processed with interval=10s triggers single-frame fallback safely
    short_mp4 = _make_synthetic_mp4(tmp_path / "short_2s.mp4", duration_seconds=2.0, resolution="640x360")
    up_short = await client.post(
        "/api/v1/videos/upload",
        data={"title": "Short Clip"},
        files={"file": ("short_2s.mp4", short_mp4.read_bytes(), "video/mp4")},
    )
    assert up_short.status_code == 201
    short_id = up_short.json()["id"]
    short_proc = await client.post(
        f"/api/v1/videos/{short_id}/process",
        json={"interval_seconds": 10.0, "max_frames": 60},
    )
    assert short_proc.status_code == 200
    assert short_proc.json()["extracted_frames_count"] >= 1


@pytest.mark.asyncio
async def test_corrupted_upload_oversize_duplicate_and_ffmpeg_timeout_cleanup(
    reliability_env, monkeypatch
) -> None:
    """Verify corrupted media (422), oversize (413), FFmpeg timeouts (422), duplicate uploads, and zero orphan files."""
    client, settings, tmp_path = reliability_env

    # 1. Corrupted bytes uploaded with .mp4 extension -> auto-process fails gracefully, explicit process -> 422, no orphans
    bad_upload = await client.post(
        "/api/v1/videos/upload",
        data={"title": "Corrupted Clip"},
        files={"file": ("broken.mp4", b"NOT_A_VALID_MP4_STREAM_" * 50, "video/mp4")},
    )
    assert bad_upload.status_code == 201
    bad_data = bad_upload.json()
    assert bad_data["status"] != "processed"
    assert list(settings.videos_dir.glob("*.tmp")) == []

    bad_proc = await client.post(f"/api/v1/videos/{bad_data['id']}/process")
    assert bad_proc.status_code == 422
    assert not (settings.thumbnails_dir / f"{bad_data['id']}.jpg").exists()
    assert not (settings.frames_dir / bad_data["id"]).exists()

    # 2. Oversize streaming rejection (max_upload_size_mb=1) cleans up staged .tmp file
    settings.max_upload_size_mb = 1
    oversize_payload = b"\x00\x00\x00\x18ftypmp42" + (b"Z" * (1024 * 1024 + 4096))
    over_res = await client.post(
        "/api/v1/videos/upload",
        data={"title": "Oversized"},
        files={"file": ("too_big.mp4", oversize_payload, "video/mp4")},
    )
    assert over_res.status_code == 413
    assert list(settings.videos_dir.glob("*.tmp")) == []
    settings.max_upload_size_mb = 1024

    # 3. Duplicate upload produces distinct IDs; deleting one keeps the other streamable
    valid_mp4 = _make_synthetic_mp4(tmp_path / "dup.mp4", duration_seconds=2.5)
    raw = valid_mp4.read_bytes()
    d1 = await client.post(
        "/api/v1/videos/upload",
        data={"title": "Dup 1"},
        files={"file": ("dup.mp4", raw, "video/mp4")},
    )
    d2 = await client.post(
        "/api/v1/videos/upload",
        data={"title": "Dup 2"},
        files={"file": ("dup.mp4", raw, "video/mp4")},
    )
    assert d1.status_code == 201 and d2.status_code == 201
    id1, id2 = d1.json()["id"], d2.json()["id"]
    assert id1 != id2
    assert (await client.delete(f"/api/v1/videos/{id1}")).status_code == 204
    assert (await client.get(f"/api/v1/videos/{id2}/stream")).status_code == 200

    # 4. Simulated FFmpeg subprocess timeout -> clean 422 JSON, no stranded frames or tmp files
    def _timeout_run(*_args, **_kwargs):
        raise subprocess.TimeoutExpired(cmd="ffmpeg", timeout=60)

    monkeypatch.setattr(ffmpeg_service.subprocess, "run", _timeout_run)
    timeout_res = await client.post(f"/api/v1/videos/{id2}/process")
    assert timeout_res.status_code == 422
    assert "timed out" in timeout_res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_original_recording_sha256_preserved_on_combined_export_and_delete_cleanup(
    reliability_env,
) -> None:
    """Ensure combined MP4 export leaves original recording byte-for-byte identical and session delete removes exports."""
    client, settings, tmp_path = reliability_env

    # Create + start session
    s_res = await client.post(
        "/api/v1/simulation/sessions",
        json={
            "title": "SHA256 Export Verification",
            "procedure_type": "laparoscopic_cholecystectomy",
            "simulation_type": "box_trainer",
            "sampling_fps": 1.0,
            "aruco_enabled": False,
        },
    )
    assert s_res.status_code == 201
    sid = s_res.json()["id"]
    assert (await client.post(f"/api/v1/simulation/sessions/{sid}/start")).status_code == 200

    # Add synchronized narration segment (real WAV on Windows SAPI5 or gracefully check if generated)
    nar_res = await client.post(
        f"/api/v1/simulation/sessions/{sid}/narration",
        json={
            "curriculum_stage": "calot_triangle_dissection",
            "start_timestamp": 1.0,
            "synthesize_audio": True,
            "teaching_mode": "curriculum_guided",
        },
    )
    assert nar_res.status_code == 201
    assert (await client.post(f"/api/v1/simulation/sessions/{sid}/stop")).status_code == 200

    # Upload recorded MP4 simulation video
    sim_mp4 = _make_synthetic_mp4(tmp_path / "sim_capture.mp4", duration_seconds=5.0)
    up_rec = await client.post(
        f"/api/v1/simulation/sessions/{sid}/recording",
        files={"file": ("sim_capture.mp4", sim_mp4.read_bytes(), "video/mp4")},
    )
    assert up_rec.status_code == 201
    vid_id = up_rec.json()["video_id"]

    stored_matches = list(settings.videos_dir.glob(f"{vid_id}.*"))
    assert len(stored_matches) == 1
    stored_orig = stored_matches[0]
    assert stored_orig.is_file()
    hash_before = _sha256(stored_orig)

    exp_res = await client.get(f"/api/v1/simulation/sessions/{sid}/export-combined")
    assert exp_res.status_code == 200
    assert exp_res.headers["content-type"].startswith("video/mp4")
    assert len(exp_res.content) > 1000

    # Original video bytes MUST remain identical
    hash_after = _sha256(stored_orig)
    assert hash_before == hash_after

    export_file = settings.videos_dir / "exports" / f"sim_{sid}_combined.mp4"
    vtt_file = settings.videos_dir / "exports" / f"sim_{sid}_captions.vtt"
    tmp_export = settings.videos_dir / "exports" / f".tmp_sim_{sid}_combined.mp4"
    assert export_file.is_file() and vtt_file.is_file()
    assert not tmp_export.exists()

    # Probe exported MP4 has subtitle stream (and audio stream if WAV generated)
    ffprobe_bin = resolve_ffprobe_bin(settings)
    assert ffprobe_bin
    probe_out = subprocess.run(
        [ffprobe_bin, "-v", "quiet", "-print_format", "json", "-show_streams", str(export_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert probe_out.returncode == 0
    assert "mov_text" in probe_out.stdout

    # Delete simulation session -> cleans up exports, captions, sim frames, sim narration
    assert (await client.delete(f"/api/v1/simulation/sessions/{sid}")).status_code == 204
    assert not export_file.exists()
    assert not vtt_file.exists()


@pytest.mark.asyncio
async def test_api_edge_cases_deleted_files_on_disk_and_database_restart_recovery(
    reliability_env,
) -> None:
    """Verify clean 404/422 responses for invalid IDs, negative values, deleted media files, and SQLite restart recovery."""
    client, settings, tmp_path = reliability_env

    # 1. Non-existent IDs across video & simulation APIs -> 404 (never 500)
    assert (await client.get("/api/v1/videos/nonexistent-vid")).status_code == 404
    assert (await client.get("/api/v1/videos/nonexistent-vid/stream")).status_code == 404
    assert (await client.get("/api/v1/videos/nonexistent-vid/thumbnail")).status_code == 404
    assert (await client.get("/api/v1/simulation/sessions/nonexistent-sid")).status_code == 404
    assert (await client.post("/api/v1/simulation/sessions/nonexistent-sid/start")).status_code == 404
    assert (await client.get("/api/v1/simulation/sessions/nonexistent-sid/export-combined")).status_code == 404

    # 2. Invalid payloads & negative timestamps -> 422 / 400
    assert (
        await client.post(
            "/api/v1/simulation/sessions",
            json={"title": "Bad FPS", "sampling_fps": -1.0},
        )
    ).status_code == 422

    # Create session & test invalid frame bytes + negative timestamps
    sid = (
        await client.post(
            "/api/v1/simulation/sessions",
            json={"title": "Edge Case Session", "procedure_type": "laparoscopic_cholecystectomy"},
        )
    ).json()["id"]
    await client.post(f"/api/v1/simulation/sessions/{sid}/start")

    assert (
        await client.post(
            f"/api/v1/simulation/sessions/{sid}/events",
            json={"timestamp": -2.5, "note": "Negative timestamp test", "kind": "study_note"},
        )
    ).status_code == 422
    assert (
        await client.post(
            f"/api/v1/simulation/sessions/{sid}/frames",
            data={"timestamp_seconds": "1.0"},
            files={"file": ("corrupt.jpg", b"not_a_jpeg_payload", "image/jpeg")},
        )
    ).status_code == 400
    assert (
        await client.post(
            f"/api/v1/simulation/sessions/{sid}/narration",
            json={"curriculum_stage": None, "custom_text": "   ", "start_timestamp": 0.0},
        )
    ).status_code == 400

    # Valid note + narration for persistence verification + deleted-file resilience
    assert (
        await client.post(
            f"/api/v1/simulation/sessions/{sid}/events",
            json={"timestamp": 3.0, "note": "Persisted simulation note", "kind": "study_note"},
        )
    ).status_code == 201
    nar = await client.post(
        f"/api/v1/simulation/sessions/{sid}/narration",
        json={"curriculum_stage": "preparation", "start_timestamp": 2.0, "synthesize_audio": True},
    )
    assert nar.status_code == 201
    nar_id = nar.json()["id"]

    # Upload & process valid video, create lesson, then manually remove underlying files from disk
    valid_mp4 = _make_synthetic_mp4(tmp_path / "disk_delete.mp4", duration_seconds=3.0)
    vid = (
        await client.post(
            "/api/v1/videos/upload",
            data={"title": "Disk Deletion Check"},
            files={"file": ("disk_delete.mp4", valid_mp4.read_bytes(), "video/mp4")},
        )
    ).json()
    vid_id = vid["id"]

    lesson_res = await client.post(
        f"/api/v1/videos/{vid_id}/lesson/generate",
        json={"synthesize_audio": True, "use_ollama": False},
    )
    assert lesson_res.status_code == 200
    lesson = lesson_res.json()
    seg_id = lesson["segments"][0]["id"]
    frames = (await client.get(f"/api/v1/videos/{vid_id}/frames")).json()["items"]
    assert frames

    # Unlink all underlying local storage files manually while DB rows still exist
    for vf in settings.videos_dir.glob(f"{vid_id}.*"):
        vf.unlink(missing_ok=True)
    (settings.thumbnails_dir / f"{vid_id}.jpg").unlink(missing_ok=True)
    for jpg in (settings.frames_dir / vid_id).glob("*.jpg"):
        jpg.unlink(missing_ok=True)
    for wav in (settings.narration_dir / vid_id).glob("*.wav"):
        wav.unlink(missing_ok=True)
    for wav in (settings.narration_dir / f"sim_{sid}").glob("*.wav"):
        wav.unlink(missing_ok=True)

    # Every file-serving endpoint must cleanly return 404 JSON rather than 500
    assert (await client.get(f"/api/v1/videos/{vid_id}/stream")).status_code == 404
    assert (await client.get(f"/api/v1/videos/{vid_id}/thumbnail")).status_code == 404
    assert (await client.get(f"/api/v1/videos/{vid_id}/frames/{frames[0]['id']}/image")).status_code == 404
    assert (await client.get(f"/api/v1/videos/{vid_id}/narration/{seg_id}/audio")).status_code == 404
    assert (await client.get(f"/api/v1/simulation/sessions/{sid}/narration/{nar_id}/audio")).status_code == 404

    # 3. Database restart recovery: spin up a fresh engine + FastAPI app against the exact same SQLite DB
    engine2 = create_async_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
    )
    session_factory2 = async_sessionmaker(
        bind=engine2, class_=AsyncSession, expire_on_commit=False
    )
    app2 = create_app()

    async def override_get_db2():
        async with session_factory2() as session:
            yield session

    app2.dependency_overrides[get_db] = override_get_db2
    app2.dependency_overrides[get_settings] = lambda: settings

    try:
        async with AsyncClient(transport=ASGITransport(app=app2), base_url="http://testserver") as client2:
            v_check = await client2.get(f"/api/v1/videos/{vid_id}")
            assert v_check.status_code == 200
            assert v_check.json()["title"] == "Disk Deletion Check"

            s_check = await client2.get(f"/api/v1/simulation/sessions/{sid}")
            assert s_check.status_code == 200
            assert any(
                ev["educational_explanation"] == "Persisted simulation note"
                for ev in s_check.json()["events"]
            )
            assert len(s_check.json()["narration_segments"]) == 1
    finally:
        await engine2.dispose()
