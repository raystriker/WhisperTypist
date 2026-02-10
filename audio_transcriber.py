"""
Audio transcription using OpenAI's Whisper model via HuggingFace Transformers.

This module provides speech-to-text functionality with automatic device detection
and optimized attention mechanisms.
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
    batch_size: int = 24
) -> str:
    """
    Transcribes speech from a WAV file using OpenAI's Whisper model.

    Args:
        wav_file: Path to the WAV file to be transcribed
        model_name: HuggingFace model identifier (default: openai/whisper-medium)
        device: Target device ('cuda', 'cpu', or 'mps'). Auto-detected if None
        chunk_length_s: Length of audio chunks in seconds for processing
        batch_size: Number of chunks to process in parallel

    Returns:
        The transcribed text from the speech in the WAV file

    Raises:
        FileNotFoundError: If the WAV file does not exist
        RuntimeError: If transcription fails
        ValueError: If the audio file format is invalid
    """
    # Validate input file
    wav_path = Path(wav_file)
    if not wav_path.exists():
        error_msg = f"Audio file not found: {wav_path}"
        logger.error(error_msg)
        raise FileNotFoundError(error_msg)

    # Auto-detect device if not specified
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

    # Determine optimal attention implementation
    use_flash_attn = is_flash_attn_2_available()
    attn_implementation = "flash_attention_2" if use_flash_attn else "sdpa"
    logger.debug(f"Using attention implementation: {attn_implementation}")

    try:
        # Initialize transcription pipeline
        logger.info(f"Loading model {model_name} on device {device}")
        pipe = pipeline(
            "automatic-speech-recognition",
            model=model_name,
            torch_dtype=torch.float16 if device != "cpu" else torch.float32,
            device=device,
            model_kwargs={"attn_implementation": attn_implementation},
        )

        # Perform transcription
        logger.info(f"Transcribing audio file: {wav_path}")
        outputs = pipe(
            str(wav_file),
            chunk_length_s=chunk_length_s,
            batch_size=batch_size,
            return_timestamps=False
        )

        transcribed_text = outputs['text']
        logger.info(f"Transcription complete: {len(transcribed_text)} characters")
        logger.debug(f"Transcribed text: {transcribed_text}")

        return transcribed_text

    except Exception as e:
        logger.error(f"Transcription failed: {str(e)}", exc_info=True)
        raise RuntimeError(f"Failed to transcribe audio: {str(e)}") from e
