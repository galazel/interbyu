"""Speech support for the interview.

Audio is an optional layer over a text interview, not a requirement of it.

**Speech to text** runs here, on the server: Whisper is the only part that
genuinely cannot happen in the browser, and an answer must be transcribed
before it can be scored.

**Text to speech** deliberately does not run here. The API returns the text a
voice should read (`question_audio_text`) and the browser speaks it with the
built-in SpeechSynthesis API. The previous implementation shipped a Kokoro
pipeline that wrote WAV files to local disk — which cost a heavy dependency, a
second model in memory, and files that do not survive a restart or exist on
other instances, all to say a sentence the browser can already say for free.

Whisper is loaded once, lazily. Importing it at module scope cost hundreds of
megabytes and blocked process startup even for requests that never used audio.
"""

import logging
import tempfile
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)

ALLOWED_AUDIO_SUFFIXES = {".wav", ".mp3", ".m4a", ".webm", ".ogg", ".flac", ".mp4"}


class TranscriptionUnavailable(RuntimeError):
    """Whisper could not be loaded or the audio could not be decoded."""


class UnsupportedAudioType(ValueError):
    pass


_whisper_lock = Lock()


@lru_cache
def _load_whisper() -> Any:
    from faster_whisper import WhisperModel

    return WhisperModel(
        settings.whisper_model,
        device=settings.whisper_device,
        compute_type=settings.whisper_compute_type,
    )


def get_whisper() -> Any:
    # lru_cache alone permits concurrent first calls to load separate models.
    with _whisper_lock:
        return _load_whisper()


def transcribe_file(path: str) -> str:
    try:
        segments, _info = get_whisper().transcribe(path)
        return "".join(segment.text for segment in segments).strip()
    except ImportError as exc:
        raise TranscriptionUnavailable(
            "Speech-to-text is not available on this server. Type your answer instead."
        ) from exc
    except Exception as exc:
        logger.exception("Transcription failed for %s", path)
        raise TranscriptionUnavailable(
            "The audio could not be transcribed. Try again or type your answer."
        ) from exc


def transcribe_bytes(content: bytes, filename: str) -> str:
    """Transcribe an uploaded recording.

    Whisper reads from a path, so the upload is spooled to a temp file that is
    removed even when transcription raises.
    """
    suffix = Path(filename or "answer.webm").suffix.lower()

    if suffix not in ALLOWED_AUDIO_SUFFIXES:
        raise UnsupportedAudioType(
            f"Unsupported audio format '{suffix or filename}'. "
            f"Supported: {', '.join(sorted(ALLOWED_AUDIO_SUFFIXES))}."
        )

    if not content:
        raise UnsupportedAudioType("The uploaded recording is empty.")

    if len(content) > settings.max_audio_bytes:
        raise UnsupportedAudioType(
            f"Recording exceeds the {settings.max_audio_bytes // (1024 * 1024)}MB limit."
        )

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp:
        temp.write(content)
        path = temp.name

    try:
        return transcribe_file(path)
    finally:
        try:
            Path(path).unlink(missing_ok=True)
        except OSError:
            logger.warning("Could not remove temp audio %s", path, exc_info=True)
