"""
Configuration management for WhisperTypist 2.0 (GNOME edition).

Supports GSettings (primary, when installed system-wide), YAML files (for
development), and environment variables (for containers/testing).
"""

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

logger = logging.getLogger(__name__)

# GSettings schema ID — only available when properly installed via meson/RPM
GSETTINGS_SCHEMA = "org.whispertypist.WhisperTypist"


@dataclass
class AudioConfig:
    """Audio recording configuration."""

    sample_rate: int = 16000  # Optimal for Whisper (was 44100 in v1)
    channels: int = 1  # Mono (was 2 in v1 — Whisper only needs mono)

    def __post_init__(self) -> None:
        if self.sample_rate not in (16000, 22050, 44100, 48000):
            logger.warning("Unusual sample rate: %d", self.sample_rate)
        if self.channels not in (1, 2):
            raise ValueError("channels must be 1 or 2")


@dataclass
class TranscriptionConfig:
    """Whisper model configuration."""

    model_name: str = "openai/whisper-medium"
    device: Optional[str] = None  # Auto-detect if None
    language: Optional[str] = None  # Auto-detect if None
    chunk_length_s: int = 30
    batch_size: int = 24

    def __post_init__(self) -> None:
        if self.chunk_length_s <= 0:
            raise ValueError("chunk_length_s must be positive")
        if self.batch_size <= 0:
            raise ValueError("batch_size must be positive")


@dataclass
class WhisperTypistConfig:
    """Root configuration for WhisperTypist."""

    audio: AudioConfig = field(default_factory=AudioConfig)
    transcription: TranscriptionConfig = field(default_factory=TranscriptionConfig)

    @classmethod
    def from_gsettings(cls) -> "WhisperTypistConfig":
        """Load configuration from GSettings (requires installed schema)."""
        try:
            import gi

            gi.require_version("Gio", "2.0")
            from gi.repository import Gio

            schema_source = Gio.SettingsSchemaSource.get_default()
            if schema_source is None or schema_source.lookup(GSETTINGS_SCHEMA, True) is None:
                raise RuntimeError("GSettings schema not installed")

            settings = Gio.Settings.new(GSETTINGS_SCHEMA)

            model_name = settings.get_string("model-name")
            language = settings.get_string("language") or None
            sample_rate = settings.get_int("sample-rate")
            device = settings.get_string("device") or None

            return cls(
                audio=AudioConfig(sample_rate=sample_rate),
                transcription=TranscriptionConfig(
                    model_name=model_name,
                    language=language,
                    device=device,
                ),
            )

        except Exception as e:
            logger.debug("GSettings not available: %s", e)
            raise

    @classmethod
    def from_yaml(cls, path: Path) -> "WhisperTypistConfig":
        """Load configuration from a YAML file."""
        with open(path) as f:
            data = yaml.safe_load(f) or {}

        return cls(
            audio=AudioConfig(**data.get("audio", {})),
            transcription=TranscriptionConfig(**data.get("transcription", {})),
        )

    @classmethod
    def from_env(cls) -> "WhisperTypistConfig":
        """Load configuration from environment variables."""

        def env(key: str, default: Optional[str] = None) -> Optional[str]:
            return os.getenv(f"WHISPERTYPIST_{key}", default)

        return cls(
            audio=AudioConfig(
                sample_rate=int(env("SAMPLE_RATE", "16000")),
            ),
            transcription=TranscriptionConfig(
                model_name=env("MODEL_NAME", "openai/whisper-medium"),
                device=env("DEVICE"),
                language=env("LANGUAGE"),
            ),
        )

    @classmethod
    def load(cls) -> "WhisperTypistConfig":
        """Load config with fallback: GSettings → config.yaml → env vars → defaults."""
        try:
            return cls.from_gsettings()
        except Exception:
            pass

        config_path = Path("config.yaml")
        if config_path.exists():
            try:
                return cls.from_yaml(config_path)
            except Exception as e:
                logger.warning("Failed to load config.yaml: %s", e)

        return cls.from_env()
