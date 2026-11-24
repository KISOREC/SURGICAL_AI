"""Automated tests for Surgical AI Milestone 1 API endpoints."""

from pathlib import Path
import sys
import tempfile

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings, get_settings  # noqa: E402
from app.database.session import Base, get_db  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest_asyncio.fixture
async def test_client():
    """Provide an isolated FastAPI client backed by a temporary SQLite DB and storage dir."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        test_settings = Settings(
            database_url=f"sqlite+aiosqlite:///{(tmp_path / 'test.db').as_posix()}",
            storage_root=str(tmp_path / "storage"),
            debug=False,
        )
        test_settings.ensure_storage_dirs()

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
            yield client

        await engine.dispose()


@pytest.mark.asyncio
async def test_health_endpoint(test_client: AsyncClient) -> None:
    response = await test_client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database_status"] == "connected"
    assert data["storage_writable"] is True
    assert "educational" in data["educational_disclaimer"].lower()


@pytest.mark.asyncio
async def test_video_upload_list_stream_metadata_and_delete(
    test_client: AsyncClient,
) -> None:
    sample_bytes = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + (b"A" * 1024)
    upload_res = await test_client.post(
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

    list_res = await test_client.get("/api/v1/videos")
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1

    patch_res = await test_client.patch(
        f"/api/v1/videos/{video_id}/metadata",
        json={"duration_seconds": 42.5, "width": 1280, "height": 720},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["duration_seconds"] == 42.5
    assert patch_res.json()["width"] == 1280

    full_stream = await test_client.get(f"/api/v1/videos/{video_id}/stream")
    assert full_stream.status_code == 200
    assert full_stream.content == sample_bytes

    partial_stream = await test_client.get(
        f"/api/v1/videos/{video_id}/stream",
        headers={"Range": "bytes=0-15"},
    )
    assert partial_stream.status_code == 206
    assert partial_stream.headers["content-range"] == f"bytes 0-15/{len(sample_bytes)}"
    assert partial_stream.content == sample_bytes[:16]

    delete_res = await test_client.delete(f"/api/v1/videos/{video_id}")
    assert delete_res.status_code == 204

    missing_res = await test_client.get(f"/api/v1/videos/{video_id}")
    assert missing_res.status_code == 404


@pytest.mark.asyncio
async def test_rejects_unsupported_extension_and_empty_file(
    test_client: AsyncClient,
) -> None:
    bad_ext = await test_client.post(
        "/api/v1/videos/upload",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad_ext.status_code == 400

    empty_mp4 = await test_client.post(
        "/api/v1/videos/upload",
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )
    assert empty_mp4.status_code == 400
