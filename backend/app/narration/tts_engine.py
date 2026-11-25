"""Pluggable offline Text-to-Speech (TTS) engine adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
import threading
import wave

import pyttsx3


class TTSEngineError(RuntimeError):
    """Raised when offline speech synthesis fails."""


class TTSAdapter(ABC):
    """Abstract interface for replaceable offline TTS engines."""

    engine_name: str = "base"

    @abstractmethod
    def synthesize_to_wav(
        self, text: str, output_path: Path, rate_wpm: int = 165
    ) -> float:
        """Synthesize spoken narration to a WAV file and return audio duration in seconds."""


def measure_wav_duration_seconds(wav_path: Path) -> float:
    """Read WAV header to return exact audio duration in seconds."""
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        if rate <= 0:
            return 0.0
        return round(frames / float(rate), 3)


class WindowsSAPITTSAdapter(TTSAdapter):
    """Offline Windows SAPI5 speech synthesis via pyttsx3."""

    engine_name = "pyttsx3_sapi5"
    _lock = threading.Lock()

    def synthesize_to_wav(
        self, text: str, output_path: Path, rate_wpm: int = 165
    ) -> float:
        clean_text = text.strip()
        if not clean_text:
            raise TTSEngineError("Cannot synthesize empty narration text.")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # SAPI5 COM objects must run serialized with explicit thread COM init on Windows.
        with self._lock:
            coinit_done = False
            try:
                import pythoncom  # type: ignore[import-untyped]

                pythoncom.CoInitialize()
                coinit_done = True
            except Exception:
                pythoncom = None  # noqa: F841

            try:
                engine = pyttsx3.init()
                engine.setProperty("rate", rate_wpm)
                engine.save_to_file(clean_text, str(output_path))
                engine.runAndWait()
                engine.stop()
            except Exception as exc:
                raise TTSEngineError(f"Offline TTS synthesis failed: {exc}") from exc
            finally:
                if coinit_done:
                    try:
                        import pythoncom  # type: ignore[import-untyped]

                        pythoncom.CoUninitialize()
                    except Exception:
                        pass

        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise TTSEngineError(f"TTS did not produce audio output at {output_path}.")

        return measure_wav_duration_seconds(output_path)


def get_tts_adapter(engine_name: str = "pyttsx3") -> TTSAdapter:
    """Factory returning the configured pluggable TTS adapter."""
    normalized = engine_name.strip().lower()
    if normalized in ("pyttsx3", "sapi5", "pyttsx3_sapi5"):
        return WindowsSAPITTSAdapter()
    raise TTSEngineError(f"Unsupported TTS engine '{engine_name}'.")
