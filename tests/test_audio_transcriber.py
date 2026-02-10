"""Tests for audio_transcriber module."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import torch

from audio_transcriber import transcribe


class TestTranscribe:
    """Tests for transcribe function."""

    @patch("audio_transcriber.pipeline")
    @patch("audio_transcriber.Path.exists")
    def test_transcribe_success(self, mock_exists: MagicMock, mock_pipeline: MagicMock) -> None:
        """Test successful transcription."""
        mock_exists.return_value = True
        mock_pipe = MagicMock()
        mock_pipe.return_value = {"text": "Hello, this is a test."}
        mock_pipeline.return_value = mock_pipe

        result = transcribe("test.wav")

        assert result == "Hello, this is a test."
        mock_pipeline.assert_called_once()
        mock_pipe.assert_called_once()

    @patch("audio_transcriber.Path.exists")
    def test_transcribe_file_not_found(self, mock_exists: MagicMock) -> None:
        """Test transcription with missing file."""
        mock_exists.return_value = False

        with pytest.raises(FileNotFoundError):
            transcribe("nonexistent.wav")

    @patch("audio_transcriber.pipeline")
    @patch("audio_transcriber.Path.exists")
    @patch("audio_transcriber.torch.cuda.is_available")
    def test_transcribe_cuda_device(
        self,
        mock_cuda: MagicMock,
        mock_exists: MagicMock,
        mock_pipeline: MagicMock,
    ) -> None:
        """Test device selection with CUDA available."""
        mock_cuda.return_value = True
        mock_exists.return_value = True
        mock_pipe = MagicMock()
        mock_pipe.return_value = {"text": "test"}
        mock_pipeline.return_value = mock_pipe

        transcribe("test.wav")

        # Check that pipeline was called with cuda device
        pipeline_kwargs = mock_pipeline.call_args[1]
        assert pipeline_kwargs["device"] == "cuda"
        assert pipeline_kwargs["torch_dtype"] == torch.float16

    @patch("audio_transcriber.pipeline")
    @patch("audio_transcriber.Path.exists")
    @patch("audio_transcriber.torch.cuda.is_available")
    def test_transcribe_cpu_device(
        self,
        mock_cuda: MagicMock,
        mock_exists: MagicMock,
        mock_pipeline: MagicMock,
    ) -> None:
        """Test device selection with CPU only."""
        mock_cuda.return_value = False
        mock_exists.return_value = True
        mock_pipe = MagicMock()
        mock_pipe.return_value = {"text": "test"}
        mock_pipeline.return_value = mock_pipe

        transcribe("test.wav")

        # Check that pipeline was called with cpu device
        pipeline_kwargs = mock_pipeline.call_args[1]
        assert pipeline_kwargs["device"] == "cpu"
        assert pipeline_kwargs["torch_dtype"] == torch.float32

    @patch("audio_transcriber.pipeline")
    @patch("audio_transcriber.Path.exists")
    def test_transcribe_custom_model(
        self, mock_exists: MagicMock, mock_pipeline: MagicMock
    ) -> None:
        """Test transcription with custom model."""
        mock_exists.return_value = True
        mock_pipe = MagicMock()
        mock_pipe.return_value = {"text": "test"}
        mock_pipeline.return_value = mock_pipe

        transcribe("test.wav", model_name="openai/whisper-large")

        pipeline_args = mock_pipeline.call_args[1]
        assert pipeline_args["model"] == "openai/whisper-large"

    @patch("audio_transcriber.pipeline")
    @patch("audio_transcriber.Path.exists")
    def test_transcribe_error_handling(
        self, mock_exists: MagicMock, mock_pipeline: MagicMock
    ) -> None:
        """Test error handling during transcription."""
        mock_exists.return_value = True
        mock_pipeline.side_effect = Exception("Model loading failed")

        with pytest.raises(RuntimeError) as exc_info:
            transcribe("test.wav")

        assert "Failed to transcribe audio" in str(exc_info.value)
