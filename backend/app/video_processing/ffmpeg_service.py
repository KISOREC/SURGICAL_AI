"""FFmpeg and FFprobe integration for video probing, thumbnail generation, and timestamped frame extraction."""

from dataclasses import dataclass
import json
from pathlib import Path
import re
import shutil
import subprocess

from PIL import Image

from app.core.config import Settings

SHOWINFO_PTS_PATTERN = re.compile(r"pts_time:([0-9]+(?:\.[0-9]+)?)")

FFPROBE_TIMEOUT_SECONDS = 60.0
THUMBNAIL_TIMEOUT_SECONDS = 60.0
FRAME_EXTRACT_TIMEOUT_SECONDS = 180.0


def _run_subprocess(
    cmd: list[str], *, timeout_seconds: float, error_prefix: str
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        raise VideoProcessingError(
            f"{error_prefix}: process timed out after {int(timeout_seconds)}s."
        ) from exc


class FFmpegNotAvailableError(RuntimeError):
    """Raised when ffmpeg or ffprobe binaries cannot be located."""


class VideoProcessingError(RuntimeError):
    """Raised when ffmpeg/ffprobe fails to process a media file."""


@dataclass
class VideoProbeResult:
    duration_seconds: float | None
    fps: float | None
    width: int | None
    height: int | None
    codec: str | None


@dataclass
class ExtractedFrameInfo:
    frame_index: int
    timestamp_seconds: float
    file_path: Path
    width: int | None
    height: int | None


def _resolve_binary(configured_path: str | None, name: str) -> str | None:
    if configured_path:
        candidate = Path(configured_path)
        if candidate.is_file():
            return str(candidate)
    found = shutil.which(name)
    if found:
        return found
    portable = Path(f"E:/tools/ffmpeg/{name}.exe")
    if portable.is_file():
        return str(portable)
    return None


def resolve_ffmpeg_bin(settings: Settings) -> str | None:
    return _resolve_binary(settings.ffmpeg_path, "ffmpeg")


def resolve_ffprobe_bin(settings: Settings) -> str | None:
    return _resolve_binary(settings.ffprobe_path, "ffprobe")


def _parse_frame_rate(rate_str: str | None) -> float | None:
    if not rate_str or rate_str == "0/0":
        return None
    if "/" in rate_str:
        num_str, den_str = rate_str.split("/", 1)
        try:
            num = float(num_str)
            den = float(den_str)
            if den > 0:
                return round(num / den, 3)
        except ValueError:
            return None
    try:
        val = float(rate_str)
        return round(val, 3) if val > 0 else None
    except ValueError:
        return None


def probe_video(video_path: Path, settings: Settings) -> VideoProbeResult:
    """Extract duration, FPS, resolution, and codec metadata using ffprobe."""
    ffprobe_bin = resolve_ffprobe_bin(settings)
    if not ffprobe_bin:
        raise FFmpegNotAvailableError(
            "ffprobe binary not found. Install FFmpeg or configure FFMPEG_PATH / FFPROBE_PATH."
        )

    cmd = [
        ffprobe_bin,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    result = _run_subprocess(
        cmd,
        timeout_seconds=FFPROBE_TIMEOUT_SECONDS,
        error_prefix=f"ffprobe failed for {video_path.name}",
    )
    if result.returncode != 0:
        raise VideoProcessingError(
            f"ffprobe failed for {video_path.name}: {result.stderr.strip() or 'unknown error'}"
        )

    try:
        payload = json.loads(result.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise VideoProcessingError("ffprobe returned invalid JSON output.") from exc

    video_stream = next(
        (s for s in payload.get("streams", []) if s.get("codec_type") == "video"),
        {},
    )
    fmt = payload.get("format", {})

    raw_duration = video_stream.get("duration") or fmt.get("duration")
    duration_seconds: float | None = None
    if raw_duration is not None:
        try:
            parsed = float(raw_duration)
            if parsed > 0:
                duration_seconds = round(parsed, 3)
        except (TypeError, ValueError):
            duration_seconds = None

    fps = _parse_frame_rate(video_stream.get("avg_frame_rate")) or _parse_frame_rate(
        video_stream.get("r_frame_rate")
    )
    width = int(video_stream["width"]) if video_stream.get("width") else None
    height = int(video_stream["height"]) if video_stream.get("height") else None
    codec = video_stream.get("codec_name")

    return VideoProbeResult(
        duration_seconds=duration_seconds,
        fps=fps,
        width=width,
        height=height,
        codec=codec,
    )


def generate_thumbnail(
    video_path: Path,
    output_path: Path,
    settings: Settings,
    duration_seconds: float | None = None,
) -> Path:
    """Generate a representative JPEG thumbnail for a surgical video."""
    ffmpeg_bin = resolve_ffmpeg_bin(settings)
    if not ffmpeg_bin:
        raise FFmpegNotAvailableError("ffmpeg binary not found.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    seek_seconds = 0.0
    if duration_seconds and duration_seconds > 0.5:
        seek_seconds = round(min(2.0, duration_seconds * 0.15), 3)

    cmd = [
        ffmpeg_bin,
        "-y",
        "-ss",
        str(seek_seconds),
        "-i",
        str(video_path),
        "-frames:v",
        "1",
        "-vf",
        "scale=640:-2",
        "-q:v",
        "3",
        str(output_path),
    ]
    try:
        result = _run_subprocess(
            cmd,
            timeout_seconds=THUMBNAIL_TIMEOUT_SECONDS,
            error_prefix="Thumbnail generation failed",
        )
    except VideoProcessingError:
        output_path.unlink(missing_ok=True)
        raise

    if result.returncode != 0 or not output_path.is_file():
        # Retry from 0.0s in case keyframe seek overshot short clip
        fallback_cmd = [
            ffmpeg_bin,
            "-y",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-vf",
            "scale=640:-2",
            "-q:v",
            "3",
            str(output_path),
        ]
        try:
            fallback = _run_subprocess(
                fallback_cmd,
                timeout_seconds=THUMBNAIL_TIMEOUT_SECONDS,
                error_prefix="Thumbnail generation failed",
            )
        except VideoProcessingError:
            output_path.unlink(missing_ok=True)
            raise
        if fallback.returncode != 0 or not output_path.is_file():
            output_path.unlink(missing_ok=True)
            raise VideoProcessingError(
                f"Failed to generate thumbnail: {fallback.stderr.strip() or result.stderr.strip()}"
            )

    return output_path


def extract_timestamped_frames(
    video_path: Path,
    frames_dir: Path,
    settings: Settings,
    duration_seconds: float | None = None,
    interval_seconds: float = 2.0,
    max_frames: int = 60,
) -> list[ExtractedFrameInfo]:
    """Extract JPEG frames while preserving true decoded presentation timestamps."""
    ffmpeg_bin = resolve_ffmpeg_bin(settings)
    if not ffmpeg_bin:
        raise FFmpegNotAvailableError("ffmpeg binary not found.")

    if frames_dir.exists():
        for existing in frames_dir.glob("*.jpg"):
            existing.unlink(missing_ok=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    effective_interval = interval_seconds
    if duration_seconds and duration_seconds > 0:
        min_interval = duration_seconds / max_frames
        if min_interval > effective_interval:
            effective_interval = round(min_interval, 3)

    output_pattern = str(frames_dir / "frame_%05d.jpg")
    vf_filter = f"fps=1/{effective_interval},showinfo"

    cmd = [
        ffmpeg_bin,
        "-y",
        "-i",
        str(video_path),
        "-vf",
        vf_filter,
        "-frames:v",
        str(max_frames),
        "-q:v",
        "3",
        output_pattern,
    ]
    try:
        result = _run_subprocess(
            cmd,
            timeout_seconds=FRAME_EXTRACT_TIMEOUT_SECONDS,
            error_prefix="FFmpeg frame extraction failed",
        )
    except VideoProcessingError:
        for partial in frames_dir.glob("*.jpg"):
            partial.unlink(missing_ok=True)
        raise

    if result.returncode != 0:
        for partial in frames_dir.glob("*.jpg"):
            partial.unlink(missing_ok=True)
        raise VideoProcessingError(
            f"FFmpeg frame extraction failed: {result.stderr.strip()}"
        )

    pts_timestamps = [
        round(float(match), 3)
        for match in SHOWINFO_PTS_PATTERN.findall(result.stderr or "")
    ]
    extracted_files = sorted(frames_dir.glob("frame_*.jpg"))

    # If the clip is shorter than the interval and fps filter emitted 0 frames, capture frame 0.
    if not extracted_files:
        single_path = frames_dir / "frame_00001.jpg"
        single_cmd = [
            ffmpeg_bin,
            "-y",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-q:v",
            "3",
            str(single_path),
        ]
        try:
            single_res = _run_subprocess(
                single_cmd,
                timeout_seconds=THUMBNAIL_TIMEOUT_SECONDS,
                error_prefix="FFmpeg fallback single-frame extraction failed",
            )
        except VideoProcessingError:
            single_path.unlink(missing_ok=True)
            raise
        if single_res.returncode == 0 and single_path.is_file():
            extracted_files = [single_path]
            pts_timestamps = [0.0]
        else:
            single_path.unlink(missing_ok=True)

    frames: list[ExtractedFrameInfo] = []
    for idx, frame_file in enumerate(extracted_files):
        ts = (
            pts_timestamps[idx]
            if idx < len(pts_timestamps)
            else round(idx * effective_interval, 3)
        )
        width: int | None = None
        height: int | None = None
        try:
            with Image.open(frame_file) as img:
                width, height = img.size
        except OSError:
            pass

        frames.append(
            ExtractedFrameInfo(
                frame_index=idx,
                timestamp_seconds=ts,
                file_path=frame_file,
                width=width,
                height=height,
            )
        )

    return frames
