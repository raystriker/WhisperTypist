"""
Configuration management for WhisperTypist.

This module provides centralized configuration using environment variables
and YAML files with proper type validation.
"""

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

logger = logging.getLogger(__name__)


@dataclass
class AudioConfig:
    """Audio recording configuration."""

    chunk_size: int = 1024
    format_code: int = 8  # pyaudio.paInt16
    channels: int = 2
    sample_rate: int = 44100
    output_filename: str = "output.wav"

    def __post_init__(self) -> None:
        """Validate configuration after initialization."""
        if self.chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if self.channels not in (1, 2):
            raise ValueError("channels must be 1 (mono) or 2 (stereo)")
        if self.sample_rate not in (16000, 22050, 44100, 48000):
            logger.warning(
                f"Unusual sample rate: {self.sample_rate}. "
                "Common values are 16000, 22050, 44100, 48000"
            )


@dataclass
class TranscriptionConfig:
    """Transcription model configuration."""

    model_name: str = "openai/whisper-medium"
    device: Optional[str] = None  # Auto-detect if None
    chunk_length_s: int = 30
    batch_size: int = 24
    cache_dir: Optional[Path] = None

    def __post_init__(self) -> None:
        """Validate configuration after initialization."""
        if self.chunk_length_s <= 0:
            raise ValueError("chunk_length_s must be positive")
        if self.batch_size <= 0:
            raise ValueError("batch_size must be positive")
        if self.cache_dir is not None:
            self.cache_dir = Path(self.cache_dir)


@dataclass
class TypingConfig:
    """Keyboard typing configuration."""

    ydotool_path: Path = field(default_factory=lambda: Path.cwd() / "ydotool")
    timeout: int = 30

    def __post_init__(self) -> None:
        """Validate configuration after initialization."""
        self.ydotool_path = Path(self.ydotool_path)
        if self.timeout <= 0:
            raise ValueError("timeout must be positive")


@dataclass
class UIConfig:
    """User interface configuration."""

    background_color: str = "#101216"
    primary_button_color: str = "#007ACC"
    secondary_button_color: str = "#D32F2F"
    text_color: str = "#FFFFFF"
    button_font_size: str = "50sp"


@dataclass
class LoggingConfig:
    """Logging configuration."""

    level: str = "INFO"
    log_file: Optional[Path] = field(default_factory=lambda: Path("whispertypist.log"))
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    def __post_init__(self) -> None:
        """Validate configuration after initialization."""
        valid_levels = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
        if self.level.upper() not in valid_levels:
            raise ValueError(f"level must be one of {valid_levels}")
        self.level = self.level.upper()
        if self.log_file is not None:
            self.log_file = Path(self.log_file)


@dataclass
class WhisperTypistConfig:
    """Main configuration for WhisperTypist application."""

    audio: AudioConfig = field(default_factory=AudioConfig)
    transcription: TranscriptionConfig = field(default_factory=TranscriptionConfig)
    typing: TypingConfig = field(default_factory=TypingConfig)
    ui: UIConfig = field(default_factory=UIConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    @classmethod
    def from_yaml(cls, config_path: Path) -> "WhisperTypistConfig":
        """
        Load configuration from a YAML file.

        Args:
            config_path: Path to the YAML configuration file

        Returns:
            WhisperTypistConfig instance

        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If config file is invalid
        """
        if not config_path.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")

        logger.info(f"Loading configuration from {config_path}")

        try:
            with open(config_path, "r") as f:
                config_dict = yaml.safe_load(f)

            if config_dict is None:
                config_dict = {}

            return cls(
                audio=AudioConfig(**config_dict.get("audio", {})),
                transcription=TranscriptionConfig(**config_dict.get("transcription", {})),
                typing=TypingConfig(**config_dict.get("typing", {})),
                ui=UIConfig(**config_dict.get("ui", {})),
                logging=LoggingConfig(**config_dict.get("logging", {})),
            )
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            raise ValueError(f"Invalid configuration file: {e}") from e

    @classmethod
    def from_env(cls) -> "WhisperTypistConfig":
        """
        Load configuration from environment variables.

        Environment variables follow the pattern:
        WHISPERTYPIST_<SECTION>_<KEY>

        Example: WHISPERTYPIST_AUDIO_CHUNK_SIZE=2048

        Returns:
            WhisperTypistConfig instance
        """
        logger.info("Loading configuration from environment variables")

        def get_env(section: str, key: str, default: Optional[str] = None) -> Optional[str]:
            env_key = f"WHISPERTYPIST_{section.upper()}_{key.upper()}"
            return os.getenv(env_key, default)

        audio_config = AudioConfig(
            chunk_size=int(get_env("audio", "chunk_size", "1024")),
            channels=int(get_env("audio", "channels", "2")),
            sample_rate=int(get_env("audio", "sample_rate", "44100")),
            output_filename=get_env("audio", "output_filename", "output.wav"),
        )

        transcription_config = TranscriptionConfig(
            model_name=get_env("transcription", "model_name", "openai/whisper-medium"),
            device=get_env("transcription", "device"),
            chunk_length_s=int(get_env("transcription", "chunk_length_s", "30")),
            batch_size=int(get_env("transcription", "batch_size", "24")),
        )

        typing_config = TypingConfig(
            ydotool_path=Path(get_env("typing", "ydotool_path", "./ydotool")),
            timeout=int(get_env("typing", "timeout", "30")),
        )

        ui_config = UIConfig(
            background_color=get_env("ui", "background_color", "#101216"),
            primary_button_color=get_env("ui", "primary_button_color", "#007ACC"),
            secondary_button_color=get_env("ui", "secondary_button_color", "#D32F2F"),
            text_color=get_env("ui", "text_color", "#FFFFFF"),
        )

        logging_config = LoggingConfig(
            level=get_env("logging", "level", "INFO"),
            log_file=Path(get_env("logging", "log_file", "whispertypist.log")),
        )

        return cls(
            audio=audio_config,
            transcription=transcription_config,
            typing=typing_config,
            ui=ui_config,
            logging=logging_config,
        )

    @classmethod
    def load(cls, config_path: Optional[Path] = None) -> "WhisperTypistConfig":
        """
        Load configuration with fallback priority:
        1. YAML file (if specified and exists)
        2. Environment variables
        3. Default values

        Args:
            config_path: Optional path to YAML config file

        Returns:
            WhisperTypistConfig instance
        """
        if config_path is not None and config_path.exists():
            return cls.from_yaml(config_path)

        # Check for default config file
        default_config = Path("config.yaml")
        if default_config.exists():
            return cls.from_yaml(default_config)

        # Fall back to environment variables or defaults
        return cls.from_env()

    def to_yaml(self, output_path: Path) -> None:
        """
        Save configuration to a YAML file.

        Args:
            output_path: Path where to save the configuration
        """
        config_dict = {
            "audio": {
                "chunk_size": self.audio.chunk_size,
                "channels": self.audio.channels,
                "sample_rate": self.audio.sample_rate,
                "output_filename": self.audio.output_filename,
            },
            "transcription": {
                "model_name": self.transcription.model_name,
                "device": self.transcription.device,
                "chunk_length_s": self.transcription.chunk_length_s,
                "batch_size": self.transcription.batch_size,
            },
            "typing": {
                "ydotool_path": str(self.typing.ydotool_path),
                "timeout": self.typing.timeout,
            },
            "ui": {
                "background_color": self.ui.background_color,
                "primary_button_color": self.ui.primary_button_color,
                "secondary_button_color": self.ui.secondary_button_color,
                "text_color": self.ui.text_color,
            },
            "logging": {
                "level": self.logging.level,
                "log_file": str(self.logging.log_file) if self.logging.log_file else None,
            },
        }

        with open(output_path, "w") as f:
            yaml.dump(config_dict, f, default_flow_style=False, sort_keys=False)

        logger.info(f"Configuration saved to {output_path}")


# Create a default configuration instance
default_config = WhisperTypistConfig()
