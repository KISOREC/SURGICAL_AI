"""Automated tests for Surgical AI Milestone 1 & Milestone 2 API endpoints."""

from pathlib import Path
import subprocess
import sys
import tempfile

import pytest_asyncio
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings, get_settings  # noqa: E402
from app.database.session import Base, get_db  # noqa: E402
from app.licensing.db import dispose_all_license_engines  # noqa: E402
from app.main import create_app  # noqa: E402
from app.video_processing.ffmpeg_service import resolve_ffmpeg_bin  # noqa: E402


@pytest_asyncio.fixture
async def test_client():
    """Provide an isolated FastAPI client backed by a temporary SQLite DB and storage dir."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        test_settings = Settings(
            database_url=f"sqlite+aiosqlite:///{(tmp_path / 'test.db').as_posix()}",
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
async def test_health_endpoint(test_client) -> None:
    client, _settings, _tmp = test_client
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database_status"] == "connected"
    assert data["storage_writable"] is True
    assert data["ffmpeg_available"] is True
    assert "educational" in data["educational_disclaimer"].lower()


@pytest.mark.asyncio
async def test_video_upload_list_stream_metadata_and_delete(test_client) -> None:
    client, _settings, _tmp = test_client
    sample_bytes = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + (b"A" * 1024)
    upload_res = await client.post(
        "/api/v1/videos/upload",
        data={
            "title": "Laparoscopic Cholecystectomy Demo",
            "procedure_type": "laparoscopic_cholecystectomy",
            "description": "Simulation training clip",
        },
        files={"file": ("chole_demo.mp4", sample_bytes, "video/mp4")},
    )
    assert upload_res.status_code == 201
    uploaded = upload_res.json()
    video_id = uploaded["id"]
    assert uploaded["title"] == "Laparoscopic Cholecystectomy Demo"
    assert uploaded["file_size_bytes"] == len(sample_bytes)

    list_res = await client.get("/api/v1/videos")
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1

    patch_res = await client.patch(
        f"/api/v1/videos/{video_id}/metadata",
        json={"duration_seconds": 42.5, "width": 1280, "height": 720},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["duration_seconds"] == 42.5
    assert patch_res.json()["width"] == 1280

    full_stream = await client.get(f"/api/v1/videos/{video_id}/stream")
    assert full_stream.status_code == 200
    assert full_stream.content == sample_bytes

    partial_stream = await client.get(
        f"/api/v1/videos/{video_id}/stream",
        headers={"Range": "bytes=0-15"},
    )
    assert partial_stream.status_code == 206
    assert partial_stream.headers["content-range"] == f"bytes 0-15/{len(sample_bytes)}"
    assert partial_stream.content == sample_bytes[:16]

    delete_res = await client.delete(f"/api/v1/videos/{video_id}")
    assert delete_res.status_code == 204

    missing_res = await client.get(f"/api/v1/videos/{video_id}")
    assert missing_res.status_code == 404


@pytest.mark.asyncio
async def test_rejects_unsupported_extension_and_empty_file(test_client) -> None:
    client, _settings, _tmp = test_client
    bad_ext = await client.post(
        "/api/v1/videos/upload",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad_ext.status_code == 400

    empty_mp4 = await client.post(
        "/api/v1/videos/upload",
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )
    assert empty_mp4.status_code == 400


@pytest.mark.asyncio
async def test_ffmpeg_video_processing_frames_thumbnail_and_events(test_client) -> None:
    client, settings, tmp_path = test_client
    ffmpeg_bin = resolve_ffmpeg_bin(settings)
    assert ffmpeg_bin is not None

    sample_mp4 = tmp_path / "synthetic_laparoscopy_test.mp4"
    gen = subprocess.run(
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
        capture_output=True,
        text=True,
        check=False,
    )
    assert gen.returncode == 0, gen.stderr

    upload_res = await client.post(
        "/api/v1/videos/upload",
        data={
            "title": "Synthetic FFmpeg Test Clip",
            "procedure_type": "laparoscopic_simulation",
        },
        files={"file": ("synthetic.mp4", sample_mp4.read_bytes(), "video/mp4")},
    )
    assert upload_res.status_code == 201
    video_id = upload_res.json()["id"]

    process_res = await client.post(
        f"/api/v1/videos/{video_id}/process",
        json={"interval_seconds": 1.0, "max_frames": 10},
    )
    assert process_res.status_code == 200, process_res.text
    processed = process_res.json()
    assert processed["status"] == "processed"
    assert processed["width"] == 320
    assert processed["height"] == 240
    assert processed["fps"] == pytest.approx(10.0, abs=0.2)
    assert processed["duration_seconds"] == pytest.approx(3.0, abs=0.3)
    assert processed["codec"] == "h264"
    assert processed["extracted_frames_count"] >= 2

    thumb_res = await client.get(f"/api/v1/videos/{video_id}/thumbnail")
    assert thumb_res.status_code == 200
    assert thumb_res.headers["content-type"].startswith("image/jpeg")
    assert len(thumb_res.content) > 500

    frames_res = await client.get(f"/api/v1/videos/{video_id}/frames")
    assert frames_res.status_code == 200
    frames = frames_res.json()["items"]
    assert len(frames) == processed["extracted_frames_count"]
    timestamps = [f["timestamp_seconds"] for f in frames]
    assert timestamps == sorted(timestamps)

    frame_img_res = await client.get(frames[0]["image_url"])
    assert frame_img_res.status_code == 200
    assert frame_img_res.headers["content-type"].startswith("image/jpeg")

    # Add a study note and ensure re-processing preserves user notes
    note_res = await client.post(
        f"/api/v1/videos/{video_id}/events",
        json={
            "timestamp": 1.5,
            "title": "Instrument Entry Check",
            "note": "Review trocar orientation at 1.5s",
        },
    )
    assert note_res.status_code == 201
    note_id = note_res.json()["id"]

    reprocess_res = await client.post(
        f"/api/v1/videos/{video_id}/process",
        json={"interval_seconds": 1.5, "max_frames": 10},
    )
    assert reprocess_res.status_code == 200

    events_res = await client.get(f"/api/v1/videos/{video_id}/events")
    assert events_res.status_code == 200
    events = events_res.json()["items"]
    ingestion_events = [ev for ev in events if ev["event_type"] == "video_ingestion"]
    assert len(ingestion_events) == 1
    assert "Milestone 2" not in (ingestion_events[0]["educational_explanation"] or "")
    assert any(ev["id"] == note_id and ev["verification_status"] == "user_note" for ev in events)

    del_note = await client.delete(f"/api/v1/videos/{video_id}/events/{note_id}")
    assert del_note.status_code == 204

    del_video = await client.delete(f"/api/v1/videos/{video_id}")
    assert del_video.status_code == 204
    assert not (settings.thumbnails_dir / f"{video_id}.jpg").exists()
    assert not (settings.frames_dir / video_id).exists()


@pytest.mark.asyncio
async def test_phase_recognition_honest_unconfigured_import_and_cpu_inference(
    test_client,
) -> None:
    import json
    import torch
    from app.phase_recognition.mstcn import MSTCNPhasePipeline

    client, settings, tmp_path = test_client
    ffmpeg_bin = resolve_ffmpeg_bin(settings)
    assert ffmpeg_bin is not None

    # 1. Verify honest checkpoint_required status when models/phase is empty
    models_res = await client.get("/api/v1/phases/models")
    assert models_res.status_code == 200
    overview = models_res.json()
    assert len(overview["taxonomy"]) == 7
    assert overview["adapters"][0]["ready"] is False
    assert overview["adapters"][0]["status"] == "checkpoint_required"

    # Upload and process a synthetic 3s clip
    sample_mp4 = tmp_path / "phase_test.mp4"
    gen = subprocess.run(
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
        capture_output=True,
        text=True,
        check=False,
    )
    assert gen.returncode == 0, gen.stderr

    upload_res = await client.post(
        "/api/v1/videos/upload",
        data={"title": "Phase Test Video"},
        files={"file": ("phase_test.mp4", sample_mp4.read_bytes(), "video/mp4")},
    )
    assert upload_res.status_code == 201
    video_id = upload_res.json()["id"]

    proc_res = await client.post(
        f"/api/v1/videos/{video_id}/process",
        json={"interval_seconds": 1.0, "max_frames": 10},
    )
    assert proc_res.status_code == 200

    # 2. Analyzing without checkpoint must NOT fabricate predictions
    unready_res = await client.post(f"/api/v1/videos/{video_id}/analyze-phases")
    assert unready_res.status_code == 200
    unready_data = unready_res.json()
    assert unready_data["model_status"] == "checkpoint_required"
    assert unready_data["segments"] == []
    assert unready_data["events_created_count"] == 0

    # 3. Importing verified educator/dataset phase annotations works and normalizes labels
    import_res = await client.post(
        f"/api/v1/videos/{video_id}/phases/import",
        json={
            "segments": [
                {
                    "phase_label": "Preparation",
                    "start_timestamp": 0.0,
                    "end_timestamp": 1.5,
                },
                {
                    "phase_label": "CalotTriangleDissection",
                    "start_timestamp": 1.5,
                    "end_timestamp": 3.0,
                },
            ]
        },
    )
    assert import_res.status_code == 200
    imp_data = import_res.json()
    assert imp_data["events_created_count"] == 2
    assert imp_data["segments"][1]["phase_label"] == "calot_triangle_dissection"
    assert imp_data["segments"][1]["verification_status"] == "verified_annotation"

    # 4. Write a real CPU MS-TCN checkpoint + manifest and run genuine CPU inference
    labels = [p["id"] for p in overview["taxonomy"]]
    model = MSTCNPhasePipeline(
        num_stages=1, num_layers=2, num_f_maps=16, num_classes=len(labels)
    )
    ckpt_path = settings.models_phase_dir / "test_mstcn.pt"
    torch.save({"model_state_dict": model.state_dict()}, ckpt_path)
    (settings.models_phase_dir / "manifest.json").write_text(
        json.dumps(
            {
                "adapter_name": "mstcn_mobilenetv3_cpu",
                "model_version": "test-0.1",
                "checkpoint_file": "test_mstcn.pt",
                "num_stages": 1,
                "num_layers": 2,
                "num_f_maps": 16,
                "labels": labels,
            }
        ),
        encoding="utf-8",
    )

    ready_overview = await client.get("/api/v1/phases/models")
    assert ready_overview.status_code == 200
    assert ready_overview.json()["adapters"][0]["ready"] is True

    infer_res = await client.post(f"/api/v1/videos/{video_id}/analyze-phases")
    assert infer_res.status_code == 200, infer_res.text
    infer_data = infer_res.json()
    assert infer_data["model_status"] == "completed"
    assert infer_data["device"] == "cpu"
    assert infer_data["latency_ms"] > 0
    assert len(infer_data["segments"]) >= 1
    assert infer_data["segments"][0]["verification_status"] == "unverified"
    assert 0.0 <= infer_data["segments"][0]["confidence"] <= 1.0

    # Verify both verified_annotation and unverified AI predictions coexist cleanly in events
    events_res = await client.get(f"/api/v1/videos/{video_id}/events")
    assert events_res.status_code == 200
    statuses = {e["verification_status"] for e in events_res.json()["items"]}
    assert "verified_annotation" in statuses
    assert "unverified" in statuses


@pytest.mark.asyncio
async def test_knowledge_rag_instructor_lesson_tts_and_student_qa(test_client) -> None:
    client, settings, _tmp_path = test_client

    # 1. Seed & search medical knowledge
    list_k = await client.get("/api/v1/knowledge")
    assert list_k.status_code == 200
    assert len(list_k.json()) >= 10

    search_k = await client.get(
        "/api/v1/knowledge/search",
        params={"q": "Calot triangle cystic duct artery Critical View of Safety"},
    )
    assert search_k.status_code == 200
    items = search_k.json()["items"]
    assert len(items) >= 1
    assert any("calot" in it["chunk"]["slug"] or "critical" in it["chunk"]["slug"] for it in items)

    # Custom educator knowledge ingestion & review status update
    ingest_res = await client.post(
        "/api/v1/knowledge",
        json={
            "slug": "custom-rouviere-landmark",
            "category": "anatomy",
            "procedure_type": "laparoscopic_cholecystectomy",
            "phase_id": "calot_triangle_dissection",
            "title": "Rouviere Sulcus Orientation",
            "source_title": "Open Surgical Landmark Guide",
            "author": "Surgical Educator Team",
            "publication_or_edition": "v0.1",
            "url_or_identifier": "https://www.sages.org/safe-cholecystectomy-program/",
            "page_or_section": "Anatomical Landmarks",
            "license": "CC BY 4.0",
            "content": "Rouviere sulcus is a useful anatomical landmark on the right hepatic lobe indicating a plane above the common bile duct.",
        },
    )
    assert ingest_res.status_code == 201
    chunk_id = ingest_res.json()["id"]
    assert ingest_res.json()["educator_review_status"] == "pending_educator_review"

    review_res = await client.patch(
        f"/api/v1/knowledge/{chunk_id}/review",
        params={"review_status": "verified_educational_content"},
    )
    assert review_res.status_code == 200
    assert review_res.json()["educator_review_status"] == "verified_educational_content"

    # 2. Upload video + import verified phase + generate structured lesson with offline TTS
    sample_bytes = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + (b"B" * 1024)
    up_res = await client.post(
        "/api/v1/videos/upload",
        data={
            "title": "Cholecystectomy Teaching Case",
            "procedure_type": "laparoscopic_cholecystectomy",
        },
        files={"file": ("lesson.mp4", sample_bytes, "video/mp4")},
    )
    assert up_res.status_code == 201
    video_id = up_res.json()["id"]

    imp_res = await client.post(
        f"/api/v1/videos/{video_id}/phases/import",
        json={
            "segments": [
                {
                    "phase_label": "calot_triangle_dissection",
                    "start_timestamp": 2.0,
                    "end_timestamp": 12.0,
                }
            ]
        },
    )
    assert imp_res.status_code == 200

    lesson_res = await client.post(
        f"/api/v1/videos/{video_id}/lesson/generate",
        json={"synthesize_audio": True, "use_ollama": False},
    )
    assert lesson_res.status_code == 200, lesson_res.text
    lesson = lesson_res.json()
    seg_types = [s["segment_type"] for s in lesson["segments"]]
    assert "before_video" in seg_types
    assert "during_video" in seg_types
    assert "after_phase" in seg_types
    assert "end_summary" in seg_types
    assert len(lesson["questions"]) >= 3
    assert len(lesson["references"]) >= 1
    assert lesson["audio_generated_count"] == len(lesson["segments"])

    first_audio_url = lesson["segments"][0]["audio_url"]
    assert first_audio_url is not None
    audio_res = await client.get(first_audio_url)
    assert audio_res.status_code == 200
    assert audio_res.content[:4] == b"RIFF"

    # 3. Student timestamped Q&A enforces 4 evidence categories + out-of-scope uncertainty
    qa_res = await client.post(
        f"/api/v1/videos/{video_id}/ask",
        json={
            "question": "Explain hepatocystic triangle vs Calot triangle and Critical View of Safety",
            "timestamp": 5.0,
            "use_ollama": False,
        },
    )
    assert qa_res.status_code == 200
    qa = qa_res.json()
    assert len(qa["frame_extracted"]) >= 1
    assert len(qa["frame_inspected"]) >= 1
    assert "not visually inspected" in qa["frame_inspected"][0].lower()
    assert len(qa["ai_predictions"]) >= 1
    assert len(qa["educator_verified"]) >= 1
    assert len(qa["established_medical_knowledge"]) >= 1
    assert len(qa["uncertain_or_unverified"]) >= 1
    assert len(qa["references"]) >= 1

    # Out-of-scope question must admit uncertainty instead of forcing unrelated chunks
    oos_res = await client.post(
        f"/api/v1/videos/{video_id}/ask",
        json={
            "question": "What is the patient serum potassium lab dosage?",
            "timestamp": 5.0,
            "use_ollama": False,
        },
    )
    assert oos_res.status_code == 200
    oos = oos_res.json()
    assert oos["established_medical_knowledge"] == []
    assert "do not have verified curriculum material" in oos["answer_summary"].lower()

    # 4. Deleting video cleans up narration WAV directory
    del_res = await client.delete(f"/api/v1/videos/{video_id}")
    assert del_res.status_code == 204
    assert not (settings.narration_dir / video_id).exists()


@pytest.mark.asyncio
async def test_curriculum_guided_mode_and_tts_failure_retains_lesson(test_client) -> None:
    client, settings, tmp_path = test_client
    ffmpeg_bin = resolve_ffmpeg_bin(settings)
    assert ffmpeg_bin is not None

    sample_mp4 = tmp_path / "curriculum_test.mp4"
    gen = subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc=duration=4:size=320x240:rate=10",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(sample_mp4),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert gen.returncode == 0, gen.stderr

    up_res = await client.post(
        "/api/v1/videos/upload",
        data={"title": "Silent Laparoscopy Clip"},
        files={"file": ("silent.mp4", sample_mp4.read_bytes(), "video/mp4")},
    )
    assert up_res.status_code == 201
    video = up_res.json()
    video_id = video["id"]
    # Auto-processed on upload
    assert video["status"] == "processed"
    assert video["frame_count"] >= 2

    # Generate lesson with NO phase annotations -> curriculum_guided mode, NO fake timestamps
    lesson_res = await client.post(
        f"/api/v1/videos/{video_id}/lesson/generate",
        json={"synthesize_audio": True, "use_ollama": False},
    )
    assert lesson_res.status_code == 200
    lesson = lesson_res.json()
    assert lesson["teaching_mode"] == "curriculum_guided"
    curriculum_segs = [
        s for s in lesson["segments"] if s["segment_type"] == "curriculum_stage"
    ]
    assert len(curriculum_segs) == 7
    assert all(s["is_video_timestamped"] is False for s in curriculum_segs)
    assert all(s["timestamp"] == 0.0 for s in curriculum_segs)
    assert len(lesson["questions"]) >= 6

    # Verify frame-extracted evidence label when a real frame exists at 0.0s
    qa_res = await client.post(
        f"/api/v1/videos/{video_id}/ask",
        json={"question": "What is the Critical View of Safety?", "timestamp": 0.0, "use_ollama": False},
    )
    assert qa_res.status_code == 200
    assert "automated visual interpretation is not available" in qa_res.json()["frame_extracted"][0].lower()

    # Simulate TTS engine failure -> retains full text lesson + sets tts_error
    old_engine = settings.tts_engine
    settings.tts_engine = "unsupported_engine"
    try:
        err_lesson_res = await client.post(
            f"/api/v1/videos/{video_id}/lesson/generate",
            json={"synthesize_audio": True, "use_ollama": False},
        )
        assert err_lesson_res.status_code == 200
        err_lesson = err_lesson_res.json()
        assert err_lesson["audio_generated_count"] == 0
        assert err_lesson["tts_error"] is not None
        assert len(err_lesson["segments"]) == len(lesson["segments"])
    finally:
        settings.tts_engine = old_engine


@pytest.mark.asyncio
async def test_live_simulation_lifecycle_aruco_backpressure_qa_and_recording(
    test_client,
) -> None:
    import asyncio
    import cv2
    import numpy as np

    client, settings, tmp_path = test_client
    ffmpeg_bin = resolve_ffmpeg_bin(settings)
    assert ffmpeg_bin is not None

    # 1. Status endpoint reports honest instrument checkpoint_required + ArUco available
    st_res = await client.get("/api/v1/simulation/status")
    assert st_res.status_code == 200
    st = st_res.json()
    assert st["instrument_adapter"]["status"] == "checkpoint_required"
    assert st["instrument_adapter"]["ready"] is False
    assert st["aruco_available"] is True

    # 2. Create & transition session: created -> active -> paused -> active (stays incomplete until stop)
    create_res = await client.post(
        "/api/v1/simulation/sessions",
        json={
            "title": "Box Trainer Session 01",
            "procedure_type": "laparoscopic_cholecystectomy",
            "camera_label": "Simulated Endoscope Cam",
            "sampling_fps": 2.0,
            "aruco_enabled": True,
        },
    )
    assert create_res.status_code == 201
    session = create_res.json()
    sid = session["id"]
    assert session["status"] == "created"

    start_res = await client.post(f"/api/v1/simulation/sessions/{sid}/start")
    assert start_res.status_code == 200
    assert start_res.json()["status"] == "active"

    pause_res = await client.post(f"/api/v1/simulation/sessions/{sid}/pause")
    assert pause_res.status_code == 200
    assert pause_res.json()["status"] == "paused"

    # Frame arriving while paused must be dropped cleanly
    blank = np.full((240, 320, 3), 255, dtype=np.uint8)
    ok_enc, buf = cv2.imencode(".jpg", blank)
    assert ok_enc
    paused_frame = await client.post(
        f"/api/v1/simulation/sessions/{sid}/frames",
        data={"timestamp_seconds": "1.0"},
        files={"file": ("paused.jpg", buf.tobytes(), "image/jpeg")},
    )
    assert paused_frame.status_code == 200
    assert paused_frame.json()["dropped"] is True

    resume_res = await client.post(f"/api/v1/simulation/sessions/{sid}/resume")
    assert resume_res.status_code == 200
    assert resume_res.json()["status"] == "active"

    # 3. Synthesize an image containing a real OpenCV ArUco marker ID 7 and verify 2D detection
    canvas = np.full((320, 320, 3), 255, dtype=np.uint8)
    aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    marker_gray = cv2.aruco.generateImageMarker(aruco_dict, 7, 160)
    marker_bgr = cv2.cvtColor(marker_gray, cv2.COLOR_GRAY2BGR)
    canvas[80:240, 80:240] = marker_bgr
    ok_m, m_buf = cv2.imencode(".jpg", canvas)
    assert ok_m

    aruco_res = await client.post(
        f"/api/v1/simulation/sessions/{sid}/frames",
        data={"timestamp_seconds": "2.5", "client_dropped_delta": "1"},
        files={"file": ("aruco.jpg", m_buf.tobytes(), "image/jpeg")},
    )
    assert aruco_res.status_code == 200, aruco_res.text
    adata = aruco_res.json()
    assert adata["accepted"] is True
    assert adata["dropped"] is False
    assert adata["frame"]["aruco_markers"][0]["marker_id"] == 7
    assert adata["frame"]["aruco_markers"][0]["calibrated_3d_pose"] is False
    assert adata["frame"]["instrument_status"] == "checkpoint_required"
    assert adata["session"]["frames_dropped_count"] >= 2  # 1 paused + 1 client delta

    # Frame image serving works
    img_res = await client.get(adata["frame"]["image_url"])
    assert img_res.status_code == 200
    assert img_res.headers["content-type"].startswith("image/jpeg")

    # 4. Concurrent slow frame + second frame verifies non-blocking backpressure drop
    r_slow, r_busy = await asyncio.gather(
        client.post(
            f"/api/v1/simulation/sessions/{sid}/frames?simulate_slow_ms=350",
            data={"timestamp_seconds": "3.0"},
            files={"file": ("slow.jpg", m_buf.tobytes(), "image/jpeg")},
        ),
        client.post(
            f"/api/v1/simulation/sessions/{sid}/frames",
            data={"timestamp_seconds": "3.2"},
            files={"file": ("fast.jpg", m_buf.tobytes(), "image/jpeg")},
        ),
    )
    statuses = {(r_slow.json()["accepted"], r_slow.json()["dropped"]), (r_busy.json()["accepted"], r_busy.json()["dropped"])}
    assert (True, False) in statuses
    assert (False, True) in statuses

    # 5. Live study note + curriculum-separated Q&A
    note_res = await client.post(
        f"/api/v1/simulation/sessions/{sid}/events",
        json={"timestamp": 3.5, "title": "Grasper Positioning", "note": "Practicing triangulation"},
    )
    assert note_res.status_code == 201

    qa_res = await client.post(
        f"/api/v1/simulation/sessions/{sid}/ask",
        json={"question": "What is the Critical View of Safety?", "timestamp": 3.5, "use_ollama": False},
    )
    assert qa_res.status_code == 200
    qa = qa_res.json()
    assert len(qa["frame_captured"]) >= 1
    assert len(qa["references"]) >= 1

    # 6. Stop session -> status becomes completed; cannot restart completed session
    stop_res = await client.post(f"/api/v1/simulation/sessions/{sid}/stop")
    assert stop_res.status_code == 200
    assert stop_res.json()["status"] == "completed"

    restart_res = await client.post(f"/api/v1/simulation/sessions/{sid}/start")
    assert restart_res.status_code == 400

    # 7. Upload optional simulation recording -> creates Video lesson & transfers notes
    sim_mp4 = tmp_path / "sim_recording.mp4"
    subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc=duration=2:size=320x240:rate=10",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(sim_mp4),
        ],
        check=True,
        capture_output=True,
    )
    rec_res = await client.post(
        f"/api/v1/simulation/sessions/{sid}/recording",
        files={"file": ("sim_recording.mp4", sim_mp4.read_bytes(), "video/mp4")},
    )
    assert rec_res.status_code == 201, rec_res.text
    rec = rec_res.json()
    video_id = rec["video_id"]
    assert rec["session"]["recorded_video_id"] == video_id

    # Verify video playback stream & transferred study note work in Lesson pipeline
    stream_res = await client.get(f"/api/v1/videos/{video_id}/stream")
    assert stream_res.status_code == 200
    vid_events = await client.get(f"/api/v1/videos/{video_id}/events")
    assert any(e["verification_status"] == "user_note" for e in vid_events.json()["items"])

    # Cleanup
    assert (await client.delete(f"/api/v1/simulation/sessions/{sid}")).status_code == 204
    assert not (settings.frames_dir / f"sim_{sid}").exists()
    assert (await client.delete(f"/api/v1/videos/{video_id}")).status_code == 204


@pytest.mark.asyncio
async def test_visual_annotations_validation_and_sync_callouts(test_client) -> None:
    client, _settings, _tmp_path = test_client

    sample_bytes = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + (b"C" * 512)
    up_res = await client.post(
        "/api/v1/videos/upload",
        data={"title": "Annotation Test Clip"},
        files={"file": ("ann.mp4", sample_bytes, "video/mp4")},
    )
    assert up_res.status_code == 201
    video_id = up_res.json()["id"]

    # Reject out-of-range coordinates or spatial arrow without coordinates
    bad_coord = await client.post(
        f"/api/v1/videos/{video_id}/annotations",
        json={
            "timestamp": 1.0,
            "duration": 5.0,
            "type": "arrow",
            "target": {"x": 1.5, "y": 0.4},
            "label": "Out of bounds",
            "source": "verified_annotation",
        },
    )
    assert bad_coord.status_code == 422

    missing_target = await client.post(
        f"/api/v1/videos/{video_id}/annotations",
        json={
            "timestamp": 1.0,
            "duration": 5.0,
            "type": "arrow",
            "label": "Missing target",
            "source": "verified_annotation",
        },
    )
    assert missing_target.status_code == 422

    # Valid normalized arrow & zoom_panel
    arrow_res = await client.post(
        f"/api/v1/videos/{video_id}/annotations",
        json={
            "timestamp": 2.0,
            "duration": 5.0,
            "type": "arrow",
            "category": "anatomy",
            "target": {"x": 0.52, "y": 0.43},
            "label": "Illustrative anatomical region",
            "source": "verified_annotation",
            "confidence": 1.0,
        },
    )
    assert arrow_res.status_code == 201
    arrow_id = arrow_res.json()["id"]

    zoom_res = await client.post(
        f"/api/v1/videos/{video_id}/annotations",
        json={
            "timestamp": 3.0,
            "duration": 4.0,
            "type": "zoom_panel",
            "category": "instrument",
            "target": {"x": 0.3, "y": 0.3, "width": 0.25, "height": 0.25},
            "label": "Grasper Tip Magnified",
            "source": "cv_detection",
            "model_name": "yolo_v8_eval",
            "confidence": 0.88,
            "dim_background": True,
            "zoom_factor": 2.5,
        },
    )
    assert zoom_res.status_code == 201

    # Sync uncertainty-aware callouts when no phases exist -> creates non-spatial callout
    sync_res = await client.post(f"/api/v1/videos/{video_id}/annotations/sync-callouts")
    assert sync_res.status_code == 200
    assert sync_res.json()["items"][0]["type"] == "callout"
    assert sync_res.json()["items"][0]["target"] is None

    list_res = await client.get(f"/api/v1/videos/{video_id}/annotations")
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 3

    del_ann = await client.delete(f"/api/v1/videos/{video_id}/annotations/{arrow_id}")
    assert del_ann.status_code == 204


@pytest.mark.asyncio
async def test_simulation_manifest_validation_dedup_aruco_edge_cases_and_summary(
    test_client,
) -> None:
    import hashlib
    import json
    import cv2
    import numpy as np

    client, settings, _tmp_path = test_client

    # 1. Invalid manifest rejected honestly without fabricating detections
    inst_dir = settings.models_path / "instruments"
    inst_dir.mkdir(parents=True, exist_ok=True)
    bad_manifest = inst_dir / "manifest.json"
    bad_manifest.write_text(json.dumps({"task_type": "wrong_task"}), encoding="utf-8")
    try:
        st_bad = await client.get("/api/v1/simulation/status")
        assert st_bad.status_code == 200
        assert st_bad.json()["instrument_adapter"]["ready"] is False
        assert st_bad.json()["instrument_adapter"]["status"] == "invalid_checkpoint"
        assert "Instrument Detection Unavailable" in st_bad.json()["instrument_adapter"]["reason"]
    finally:
        bad_manifest.unlink(missing_ok=True)

    # 2. Create session with simulation_type, start, duplicate prevention & >120s timestamp test
    cr = await client.post(
        "/api/v1/simulation/sessions",
        json={
            "title": "6.1 Audit Session",
            "procedure_type": "laparoscopic_cholecystectomy",
            "simulation_type": "aruco_calibration_rig",
            "sampling_fps": 2.0,
            "aruco_enabled": True,
        },
    )
    assert cr.status_code == 201
    sess = cr.json()
    sid = sess["id"]
    assert sess["simulation_type"] == "aruco_calibration_rig"
    assert (await client.post(f"/api/v1/simulation/sessions/{sid}/start")).status_code == 200

    # Blank + occluded low-contrast frame handled gracefully with 0 ArUco markers
    dim_frame = np.full((240, 320, 3), 24, dtype=np.uint8)
    dim_frame[90:150, 120:180] = 35
    ok_d, d_buf = cv2.imencode(".jpg", dim_frame)
    assert ok_d
    r_ok = await client.post(
        f"/api/v1/simulation/sessions/{sid}/frames",
        data={"timestamp_seconds": "10.0"},
        files={"file": ("dim.jpg", d_buf.tobytes(), "image/jpeg")},
    )
    assert r_ok.status_code == 200 and r_ok.json()["accepted"] is True
    assert r_ok.json()["frame"]["aruco_markers"] == []

    # Duplicate exact image at nearly identical timestamp is prevented
    r_dup = await client.post(
        f"/api/v1/simulation/sessions/{sid}/frames",
        data={"timestamp_seconds": "10.02"},
        files={"file": ("dim.jpg", d_buf.tobytes(), "image/jpeg")},
    )
    assert r_dup.status_code == 200
    assert r_dup.json()["dropped"] is True
    assert r_dup.json()["drop_reason"] == "duplicate_frame_prevented"

    # Real ArUco marker ID 12 at > 120 seconds (2+ minute capture check)
    canvas = np.full((320, 320, 3), 255, dtype=np.uint8)
    aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    mg = cv2.aruco.generateImageMarker(aruco_dict, 12, 160)
    canvas[80:240, 80:240] = cv2.cvtColor(mg, cv2.COLOR_GRAY2BGR)
    ok_m, m_buf = cv2.imencode(".jpg", canvas)
    assert ok_m
    r_2m = await client.post(
        f"/api/v1/simulation/sessions/{sid}/frames",
        data={"timestamp_seconds": "125.5"},
        files={"file": ("aruco12.jpg", m_buf.tobytes(), "image/jpeg")},
    )
    assert r_2m.status_code == 200 and r_2m.json()["accepted"] is True
    assert r_2m.json()["frame"]["timestamp_seconds"] == 125.5
    assert r_2m.json()["frame"]["aruco_markers"][0]["marker_id"] == 12

    await client.post(
        f"/api/v1/simulation/sessions/{sid}/events",
        json={"timestamp": 125.5, "title": "Marker Check", "note": "Verified at >2min", "kind": "bookmark"},
    )
    assert (await client.post(f"/api/v1/simulation/sessions/{sid}/stop")).status_code == 200

    sum_res = await client.get(f"/api/v1/simulation/sessions/{sid}/summary")
    assert sum_res.status_code == 200
    summary = sum_res.json()
    assert summary["frames_processed_count"] == 2
    assert summary["detected_marker_ids"] == [12]
    assert "Instrument Detection Unavailable" in summary["ai_predictions_summary"]
    assert len(summary["student_notes"]) == 1
    assert "No clinical competency" in summary["competency_score_notice"]

    assert (await client.delete(f"/api/v1/simulation/sessions/{sid}")).status_code == 204


@pytest.mark.asyncio
async def test_synchronized_live_narration_recording_tts_failure_and_non_destructive_lesson(
    test_client,
) -> None:
    import hashlib
    import subprocess

    client, settings, tmp_path = test_client
    ffmpeg_bin = resolve_ffmpeg_bin(settings)
    assert ffmpeg_bin is not None

    # 1. Curriculum endpoint provides 7 structured stages
    cur_res = await client.get("/api/v1/simulation/curriculum")
    assert cur_res.status_code == 200
    stages = cur_res.json()
    assert len(stages) == 7
    assert stages[1]["id"] == "calot_triangle_dissection"
    assert len(stages[1]["relevant_anatomy"]) >= 2
    assert len(stages[1]["relevant_instruments"]) >= 2

    # 2. Create & start live session
    sess = (
        await client.post(
            "/api/v1/simulation/sessions",
            json={
                "title": "6.2 Sync Sim",
                "procedure_type": "laparoscopic_cholecystectomy",
                "simulation_type": "box_trainer",
                "sampling_fps": 1.0,
            },
        )
    ).json()
    sid = sess["id"]
    await client.post(f"/api/v1/simulation/sessions/{sid}/start")

    # 3. Record live instructor narration segment (real WAV synthesis) & update end_timestamp
    nar_res = await client.post(
        f"/api/v1/simulation/sessions/{sid}/narration",
        json={
            "curriculum_stage": "calot_triangle_dissection",
            "start_timestamp": 0.5,
            "synthesize_audio": True,
        },
    )
    assert nar_res.status_code == 201, nar_res.text
    nar = nar_res.json()
    assert nar["curriculum_stage"] == "calot_triangle_dissection"
    assert nar["audio_url"] is not None
    wav_res = await client.get(nar["audio_url"])
    assert wav_res.status_code == 200
    assert wav_res.content[:4] == b"RIFF"

    patch_res = await client.patch(
        f"/api/v1/simulation/sessions/{sid}/narration/{nar['id']}",
        json={"end_timestamp": 2.4},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["end_timestamp"] == 2.4

    # 4. Simulate TTS engine failure -> retains transcript + timestamps without failing session
    old_tts = settings.tts_engine
    settings.tts_engine = "nonexistent_engine"
    try:
        err_nar = await client.post(
            f"/api/v1/simulation/sessions/{sid}/narration",
            json={
                "curriculum_stage": "preparation",
                "start_timestamp": 2.6,
                "end_timestamp": 3.5,
                "synthesize_audio": True,
            },
        )
        assert err_nar.status_code == 201
        err_data = err_nar.json()
        assert err_data["audio_url"] is None
        assert err_data["tts_error"] is not None
        assert err_data["start_timestamp"] == 2.6
    finally:
        settings.tts_engine = old_tts

    # 5. WebVTT captions available
    vtt_res = await client.get(f"/api/v1/simulation/sessions/{sid}/captions.vtt")
    assert vtt_res.status_code == 200
    assert vtt_res.text.startswith("WEBVTT")
    assert "00:00:00.500 --> 00:00:02.400" in vtt_res.text

    await client.post(f"/api/v1/simulation/sessions/{sid}/stop")

    # 6. Upload simulation recording -> preserves original video & links live narration
    sim_webm = tmp_path / "sync_rec.webm"
    subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=teal:s=320x240:d=3",
            "-c:v",
            "libvpx",
            str(sim_webm),
        ],
        check=True,
        capture_output=True,
    )
    rec_res = await client.post(
        f"/api/v1/simulation/sessions/{sid}/recording",
        files={"file": ("sync_rec.webm", sim_webm.read_bytes(), "video/webm")},
    )
    assert rec_res.status_code == 201, rec_res.text
    vid_id = rec_res.json()["video_id"]
    assert rec_res.json()["narration_segments_linked"] == 2

    # Hash original stored video file
    vid_meta = (await client.get(f"/api/v1/videos/{vid_id}")).json()
    orig_stream = await client.get(f"/api/v1/videos/{vid_id}/stream")
    assert orig_stream.status_code == 200
    orig_sha = hashlib.sha256(orig_stream.content).hexdigest()

    # Check simulation-sync endpoint
    sync_res = await client.get(f"/api/v1/videos/{vid_id}/simulation-sync")
    assert sync_res.status_code == 200
    sync_data = sync_res.json()
    assert sync_data["is_live_simulation_recording"] is True
    assert len(sync_data["narration_segments"]) == 2
    assert sync_data["combined_export_url"] is not None

    # Regenerate separate Post-Session Narrated Lesson -> must NOT overwrite original camera video OR live sync track
    gen1 = await client.post(
        f"/api/v1/videos/{vid_id}/lesson/generate",
        json={"synthesize_audio": False, "use_ollama": False},
    )
    assert gen1.status_code == 200
    stream_after = await client.get(f"/api/v1/videos/{vid_id}/stream")
    assert hashlib.sha256(stream_after.content).hexdigest() == orig_sha
    sync_after = (await client.get(f"/api/v1/videos/{vid_id}/simulation-sync")).json()
    assert len(sync_after["narration_segments"]) == 2

    # Combined MP4 export (original video + delayed WAV + soft subtitles)
    exp_res = await client.get(sync_data["combined_export_url"])
    assert exp_res.status_code == 200, exp_res.text
    assert exp_res.headers["content-type"].startswith("video/mp4")
    assert len(exp_res.content) > 1000

    # Verify deleting exported MP4 cleanup doesn't alter test isolation
    assert (await client.delete(f"/api/v1/simulation/sessions/{sid}")).status_code == 204
    assert (await client.delete(f"/api/v1/videos/{vid_id}")).status_code == 204

