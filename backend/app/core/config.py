"""Application configuration for Surgical AI backend."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or root .env file."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Surgical AI"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = True

    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    cors_origins: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    )

    database_url: str = f"sqlite+aiosqlite:///{(PROJECT_ROOT / 'storage' / 'surgical_ai.db').as_posix()}"
    storage_root: str = str(PROJECT_ROOT / "storage")
    models_root: str = str(PROJECT_ROOT / "models")
    max_upload_size_mb: int = 1024
    allowed_video_extensions: tuple[str, ...] = (".mp4", ".mov")
    ffmpeg_path: str | None = None
    ffprobe_path: str | None = None
    phase_confidence_threshold: float = 0.60

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b-instruct"
    ollama_timeout_seconds: float = 30.0
    embedding_dimension: int = 384
    tts_engine: str = "pyttsx3"
    tts_rate_wpm: int = 165

    # Licensing & Trial Security
    enforce_licensing: bool = True
    trial_allowance_seconds: int = 36000
    trial_offline_grace_seconds: int = 900
    license_database_url: str | None = None
    license_key_pepper: str = "change-me-local-development-pepper-only"
    license_signing_private_key_path: str = str(
        PROJECT_ROOT / "storage" / "licensing" / "private_ed25519.pem"
    )
    license_public_key_path: str = str(
        PROJECT_ROOT / "storage" / "licensing" / "public_ed25519.pem"
    )
    license_admin_token: str = ""
    activation_rate_limit_max_attempts: int = 5
    activation_rate_limit_window_seconds: int = 60

    # Authorized Judge Demonstration Profile (owner-controlled via env; disabled by default)
    judge_demo_enabled: bool = False
    judge_demo_profile_name: str = "Competition Judge Demonstration"
    judge_demo_event_name: str = "Surgical AI v0.1 Evaluation"
    judge_demo_expires_at: str | None = None
    judge_demo_allowed_features: tuple[str, ...] = (
        "view_library",
        "video_upload",
        "ffmpeg_processing",
        "lesson_generation",
        "ai_qa",
        "visual_annotations",
        "live_simulation",
        "live_narration",
        "simulation_recording",
        "combined_mp4_export",
        "phase_annotation_import",
    )

    @property
    def storage_path(self) -> Path:
        path = Path(self.storage_root)
        if not path.is_absolute():
            # Guard against legacy '../storage' resolving outside PROJECT_ROOT
            if path.parts and path.parts[0] == "..":
                path = Path(*path.parts[1:]) if len(path.parts) > 1 else Path("storage")
            path = (PROJECT_ROOT / path).resolve()
        return path

    @property
    def models_path(self) -> Path:
        path = Path(self.models_root)
        if not path.is_absolute():
            path = (PROJECT_ROOT / path).resolve()
        return path

    @property
    def models_phase_dir(self) -> Path:
        return self.models_path / "phase"

    @property
    def videos_dir(self) -> Path:
        return self.storage_path / "videos"

    @property
    def thumbnails_dir(self) -> Path:
        return self.storage_path / "thumbnails"

    @property
    def frames_dir(self) -> Path:
        return self.storage_path / "frames"

    @property
    def narration_dir(self) -> Path:
        return self.storage_path / "narration"

    @property
    def licensing_dir(self) -> Path:
        return self.storage_path / "licensing"

    @property
    def resolved_license_database_url(self) -> str:
        if self.license_database_url and self.license_database_url.strip():
            return self.license_database_url.strip()
        return f"sqlite+aiosqlite:///{(self.licensing_dir / 'licensing_authority.db').as_posix()}"

    @property
    def resolved_private_key_path(self) -> Path:
        path = Path(self.license_signing_private_key_path)
        if not path.is_absolute():
            path = (PROJECT_ROOT / path).resolve()
        return path

    @property
    def resolved_public_key_path(self) -> Path:
        path = Path(self.license_public_key_path)
        if not path.is_absolute():
            path = (PROJECT_ROOT / path).resolve()
        return path

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    def ensure_storage_dirs(self) -> None:
        for directory in (
            self.storage_path,
            self.videos_dir,
            self.thumbnails_dir,
            self.frames_dir,
            self.narration_dir,
            self.licensing_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()
