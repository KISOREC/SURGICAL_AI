"""Optional CPU audio transcription for uploaded surgical videos using faster-whisper."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess

from app.core.config import Settings
from app.video_processing.ffmpeg_service import resolve_ffmpeg_bin, resolve_ffprobe_bin


@dataclass(frozen=True)
class AudioTranscriptSegment:
    start: float
    end: float
    text: str


def _video_has_audio_stream(video_path: Path, ffprobe_bin: str) -> bool:
    cmd = [
        ffprobe_bin,
        "-v",
        "quiet",
        "-select_streams",
        "a",
        "-show_entries",
        "stream=index",
        "-of",
        "csv=p=0",
        str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return res.returncode == 0 and bool((res.stdout or "").strip())


def transcribe_video_audio(
    video_path: Path,
    settings: Settings,
    max_segments: int = 24,
) -> list[AudioTranscriptSegment]:
    """Extract audio via FFmpeg and transcribe speech segments locally on CPU."""
    ffmpeg_bin = resolve_ffmpeg_bin(settings)
    ffprobe_bin = resolve_ffprobe_bin(settings)
    if not ffmpeg_bin or not ffprobe_bin or not video_path.is_file():
        return []

    if not _video_has_audio_stream(video_path, ffprobe_bin):
        return []

    temp_wav = settings.storage_path / f".tmp_audio_{video_path.stem}.wav"
    try:
        cmd = [
            ffmpeg_bin,
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "wav",
            str(temp_wav),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0 or not temp_wav.is_file() or temp_wav.stat().st_size == 0:
            return []

        from faster_whisper import WhisperModel  # type: ignore[import-untyped]

        whisper_cache = settings.models_path / "embeddings" / "whisper"
        whisper_cache.mkdir(parents=True, exist_ok=True)
        model = WhisperModel(
            "tiny",
            device="cpu",
            compute_type="int8",
            download_root=str(whisper_cache),
        )
        raw_segments, _info = model.transcribe(
            str(temp_wav),
            vad_filter=True,
            beam_size=1,
        )
        segments: list[AudioTranscriptSegment] = []
        for seg in raw_segments:
            txt = (seg.text or "").strip()
            if txt:
                segments.append(
                    AudioTranscriptSegment(
                        start=round(float(seg.start), 2),
                        end=round(float(seg.end), 2),
                        text=txt,
                    )
                )
            if len(segments) >= max_segments:
                break
        return segments
    except Exception:
        return []
    finally:
        temp_wav.unlink(missing_ok=True)
