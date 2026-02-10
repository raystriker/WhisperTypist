"""Tests for keyboard_typer module."""

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from keyboard_typer import type_text, type_text_init


class TestTypeText:
    """Tests for type_text function."""

    @patch("keyboard_typer.subprocess.run")
    @patch("keyboard_typer.Path.exists")
    def test_type_text_success(self, mock_exists: MagicMock, mock_run: MagicMock) -> None:
        """Test successful text typing."""
        mock_exists.return_value = True
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        type_text("Hello, world!")

        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert args[0] == "sudo"
        assert args[2] == "type"
        assert args[3] == "Hello, world!"
        assert mock_run.call_args[1]["shell"] is False

    @patch("keyboard_typer.Path.exists")
    def test_type_text_missing_binary(self, mock_exists: MagicMock) -> None:
        """Test error when ydotool binary is missing."""
        mock_exists.return_value = False

        with pytest.raises(FileNotFoundError):
            type_text("test")

    @patch("keyboard_typer.subprocess.run")
    @patch("keyboard_typer.Path.exists")
    def test_type_text_command_failure(
        self, mock_exists: MagicMock, mock_run: MagicMock
    ) -> None:
        """Test handling of command failure."""
        mock_exists.return_value = True
        mock_run.side_effect = subprocess.CalledProcessError(1, "cmd", stderr="error")

        with pytest.raises(subprocess.CalledProcessError):
            type_text("test")

    @patch("keyboard_typer.subprocess.run")
    @patch("keyboard_typer.Path.exists")
    def test_type_text_custom_path(
        self, mock_exists: MagicMock, mock_run: MagicMock
    ) -> None:
        """Test type_text with custom ydotool path."""
        mock_exists.return_value = True
        mock_run.return_value = MagicMock(returncode=0)
        custom_path = Path("/custom/path/ydotool")

        type_text("test", ydotool_path=custom_path)

        args = mock_run.call_args[0][0]
        assert args[1] == str(custom_path)


class TestTypeTextInit:
    """Tests for type_text_init function."""

    @patch("keyboard_typer.subprocess.run")
    @patch("keyboard_typer.Path.exists")
    def test_init_success(self, mock_exists: MagicMock, mock_run: MagicMock) -> None:
        """Test successful initialization."""
        mock_exists.return_value = True
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        type_text_init()

        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert "-n" in args  # Check for non-interactive sudo flag

    @patch("keyboard_typer.Path.exists")
    def test_init_missing_binary(self, mock_exists: MagicMock) -> None:
        """Test initialization with missing ydotool binary."""
        mock_exists.return_value = False

        with pytest.raises(FileNotFoundError):
            type_text_init()

    @patch("keyboard_typer.subprocess.run")
    @patch("keyboard_typer.Path.exists")
    def test_init_permission_error(
        self, mock_exists: MagicMock, mock_run: MagicMock
    ) -> None:
        """Test initialization with permission error."""
        mock_exists.return_value = True
        mock_run.side_effect = subprocess.CalledProcessError(
            1, "cmd", stderr="password is required"
        )

        with pytest.raises(PermissionError):
            type_text_init()
