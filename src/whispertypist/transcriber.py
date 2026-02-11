"""
Audio transcription using OpenAI's Whisper model via HuggingFace Transformers.

Preserved from the original WhisperTypist with minimal changes. The core
transcription logic is identical — only the module location changed.
"""

import logging
from pathlib import Path
from typing import Optional, Union

import torch
from transformers import pipeline
from transformers.utils import is_flash_attn_2_available

logger = logging.getLogger(__name__)


def transcribe(
    wav_file: Union[str, Path],
    model_name: str = "openai/whisper-medium",
    device: Optional[str] = None,
    chunk_length_s: int = 30,
    batch_size: int = 24,
    language: Optional[str] = None,
) -> str:
    """Transcribe speech from a WAV file using OpenAI's Whisper model.

    Args:
        wav_file: Path to the WAV file to transcribe.
        model_name: HuggingFace model identifier.
        device: Target device ('cuda', 'cpu', 'mps'). Auto-detected if None.
        chunk_length_s: Audio chunk length in seconds.
        batch_size: Number of chunks to process in parallel.
        language: Optional language code (e.g. 'en', 'es'). Auto-detected if None.

    Returns:
        Transcribed text.

    Raises:
        FileNotFoundError: If the WAV file does not exist.
        RuntimeError: If transcription fails.
    """
    wav_path = Path(wav_file)
    if not wav_path.exists():
        raise FileNotFoundError(f"Audio file not found: {wav_path}")

    if device is None:
        if torch.cuda.is_available():
            device = "cuda"
            logger.info("Using CUDA for transcription")
        elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            device = "mps"
            logger.info("Using MPS (Apple Silicon) for transcription")
        else:
            device = "cpu"
            logger.warning("No GPU detected, using CPU (this will be slower)")

    use_flash_attn = is_flash_attn_2_available()
    attn_implementation = "flash_attention_2" if use_flash_attn else "sdpa"

    try:
        logger.info("Loading model %s on device %s", model_name, device)
        pipe = pipeline(
            "automatic-speech-recognition",
            model=model_name,
            torch_dtype=torch.float16 if device != "cpu" else torch.float32,
            device=device,
            model_kwargs={"attn_implementation": attn_implementation},
        )

        generate_kwargs = {}
        if language:
            generate_kwargs["language"] = language

        logger.info("Transcribing audio file: %s", wav_path)
        outputs = pipe(
            str(wav_path),
            chunk_length_s=chunk_length_s,
            batch_size=batch_size,
            return_timestamps=False,
            generate_kwargs=generate_kwargs if generate_kwargs else None,
        )

        text = outputs["text"]
        logger.info("Transcription complete: %d characters", len(text))
        return text

    except Exception as e:
        logger.error("Transcription failed: %s", e, exc_info=True)
        raise RuntimeError(f"Failed to transcribe audio: {e}") from e
