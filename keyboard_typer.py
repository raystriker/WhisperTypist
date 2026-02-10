"""
Keyboard typing automation using ydotool.

SECURITY NOTE: This module has been updated to prevent shell injection attacks.
For production use, consider configuring sudo NOPASSWD for ydotool or using
an alternative authentication mechanism.
"""

import logging
import shlex
import subprocess
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def type_text(text: str, ydotool_path: Optional[Path] = None) -> None:
    """
    Types the given text using ydotool with proper security measures.

    Args:
        text: The text to be typed
        ydotool_path: Optional path to ydotool binary (defaults to ./ydotool)

    Raises:
        subprocess.CalledProcessError: If ydotool command fails
        FileNotFoundError: If ydotool binary is not found
    """
    if ydotool_path is None:
        ydotool_path = Path.cwd() / "ydotool"

    if not ydotool_path.exists():
        error_msg = f"ydotool binary not found at {ydotool_path}"
        logger.error(error_msg)
        raise FileNotFoundError(error_msg)

    # Use list arguments to prevent shell injection - NEVER use shell=True with user input
    command = ["sudo", str(ydotool_path), "type", text]

    try:
        logger.debug(f"Executing ydotool to type {len(text)} characters")
        result = subprocess.run(
            command,
            shell=False,  # CRITICAL: Never use shell=True with user-controlled input
            check=True,
            capture_output=True,
            text=True,
            timeout=30
        )
        logger.info("Text typed successfully")
    except subprocess.CalledProcessError as e:
        logger.error(f"ydotool command failed: {e.stderr}")
        raise
    except subprocess.TimeoutExpired:
        logger.error("ydotool command timed out after 30 seconds")
        raise


def type_text_init(ydotool_path: Optional[Path] = None) -> None:
    """
    Initialize ydotool by testing sudo access.

    SECURITY IMPROVEMENTS FOR 2026:
    Instead of storing passwords, configure sudoers to allow ydotool without password:

    Run 'sudo visudo' and add:
        your_username ALL=(ALL) NOPASSWD: /path/to/ydotool

    Or use PolicyKit for better access control.

    Args:
        ydotool_path: Optional path to ydotool binary (defaults to ./ydotool)

    Raises:
        subprocess.CalledProcessError: If initialization fails
    """
    if ydotool_path is None:
        ydotool_path = Path.cwd() / "ydotool"

    if not ydotool_path.exists():
        error_msg = f"ydotool binary not found at {ydotool_path}"
        logger.error(error_msg)
        raise FileNotFoundError(error_msg)

    # Test that sudo access is configured (should be NOPASSWD in sudoers)
    command = ["sudo", "-n", str(ydotool_path), "type", ""]

    try:
        logger.info("Testing sudo access for ydotool...")
        result = subprocess.run(
            command,
            shell=False,
            check=True,
            capture_output=True,
            text=True,
            timeout=5
        )
        logger.info("ydotool sudo access verified successfully")
    except subprocess.CalledProcessError as e:
        if "password is required" in e.stderr.lower() or e.returncode == 1:
            error_msg = (
                "Sudo access for ydotool requires password. "
                "For security, please configure NOPASSWD in sudoers. "
                "Run 'sudo visudo' and add:\n"
                f"    {subprocess.getoutput('whoami')} ALL=(ALL) NOPASSWD: {ydotool_path}"
            )
            logger.error(error_msg)
            raise PermissionError(error_msg)
        else:
            logger.error(f"ydotool initialization failed: {e.stderr}")
            raise
