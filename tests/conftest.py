"""Shared pytest fixtures."""

import pytest
from pathlib import Path


@pytest.fixture
def audio_file(tmp_path: Path) -> Path:
    """A valid .mp3 file in a temp directory."""
    f = tmp_path / "audio.mp3"
    f.write_bytes(b"\x00")
    return f


@pytest.fixture
def sample_result() -> dict:
    """Minimal transcription result dict."""
    return {
        "segments": [
            {"start": 0.0, "end": 2.5, "text": " Hello world", "speaker": "SPEAKER_00"},
            {"start": 2.5, "end": 5.0, "text": " Goodbye", "speaker": "SPEAKER_01"},
        ],
        "word_segments": [
            {"start": 0.0, "end": 0.5, "word": "Hello", "speaker": "SPEAKER_00", "score": 0.99},
            {"start": 0.6, "end": 1.0, "word": "world", "speaker": "SPEAKER_00", "score": 0.97},
        ],
    }
