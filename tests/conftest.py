"""Pytest configuration and fixtures for WhisperTypist tests."""

import logging
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def configure_logging() -> None:
    """Configure logging for tests."""
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


@pytest.fixture
def temp_audio_file(tmp_path: Path) -> Path:
    """Create a temporary audio file path for testing."""
    audio_file = tmp_path / "test_audio.wav"
    audio_file.touch()
    return audio_file


@pytest.fixture
def mock_ydotool_binary(tmp_path: Path) -> Path:
    """Create a mock ydotool binary for testing."""
    binary = tmp_path / "ydotool"
    binary.touch()
    binary.chmod(0o755)
    return binary
