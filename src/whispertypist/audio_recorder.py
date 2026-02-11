"""
Audio recording using GStreamer and PipeWire.

Replaces PyAudio with the GNOME-native GStreamer pipeline, which integrates
properly with PipeWire on modern Fedora/GNOME systems.
"""

import logging
import tempfile
import threading
from pathlib import Path
from typing import Callable, Optional

import gi

gi.require_version("Gst", "1.0")
gi.require_version("GLib", "2.0")
from gi.repository import GLib, Gst

logger = logging.getLogger(__name__)

Gst.init(None)


class AudioRecorder:
    """Records audio from the default microphone using GStreamer/PipeWire.

    Captures 16kHz mono S16LE audio (optimal for Whisper) and writes to a
    temporary WAV file. Uses autoaudiosrc which routes through PipeWire on
    modern Fedora.
    """

    PIPELINE_DESC = (
        "autoaudiosrc ! audioconvert ! audioresample ! "
        "audio/x-raw,format=S16LE,rate=16000,channels=1 ! "
        "wavenc ! filesink name=sink"
    )

    def __init__(self) -> None:
        self._pipeline: Optional[Gst.Pipeline] = None
        self._output_path: Optional[Path] = None
        self._lock = threading.Lock()
        self._on_error: Optional[Callable[[str], None]] = None

    @property
    def is_recording(self) -> bool:
        with self._lock:
            if self._pipeline is None:
                return False
            state = self._pipeline.get_state(0).state
            return state == Gst.State.PLAYING

    def start(self, on_error: Optional[Callable[[str], None]] = None) -> Path:
        """Start recording audio.

        Args:
            on_error: Optional callback invoked with error message on pipeline errors.

        Returns:
            Path to the WAV file that will contain the recorded audio.

        Raises:
            RuntimeError: If already recording or pipeline creation fails.
        """
        with self._lock:
            if self._pipeline is not None:
                raise RuntimeError("Already recording")

            self._on_error = on_error
            self._output_path = Path(tempfile.mktemp(suffix=".wav", prefix="whispertypist_"))

            try:
                self._pipeline = Gst.parse_launch(self.PIPELINE_DESC)
            except GLib.Error as e:
                raise RuntimeError(f"Failed to create GStreamer pipeline: {e.message}") from e

            sink = self._pipeline.get_by_name("sink")
            sink.set_property("location", str(self._output_path))

            bus = self._pipeline.get_bus()
            bus.add_signal_watch()
            bus.connect("message::error", self._on_bus_error)
            bus.connect("message::eos", self._on_bus_eos)

            ret = self._pipeline.set_state(Gst.State.PLAYING)
            if ret == Gst.StateChangeReturn.FAILURE:
                self._pipeline = None
                raise RuntimeError("Failed to start GStreamer pipeline")

            logger.info("Recording started → %s", self._output_path)
            return self._output_path

    def stop(self) -> Optional[Path]:
        """Stop recording and finalize the WAV file.

        Returns:
            Path to the completed WAV file, or None if not recording.
        """
        with self._lock:
            if self._pipeline is None:
                logger.warning("stop() called but not recording")
                return None

            self._pipeline.send_event(Gst.Event.new_eos())

        # Wait for EOS to propagate (outside lock to avoid deadlock with bus callbacks)
        self._pipeline.get_state(Gst.CLOCK_TIME_NONE)

        with self._lock:
            self._pipeline.set_state(Gst.State.NULL)
            self._pipeline = None

            path = self._output_path
            self._output_path = None
            logger.info("Recording stopped → %s", path)
            return path

    def _on_bus_error(
        self, bus: Gst.Bus, message: Gst.Message
    ) -> None:
        err, debug = message.parse_error()
        error_msg = f"GStreamer error: {err.message} ({debug})"
        logger.error(error_msg)
        if self._on_error:
            self._on_error(error_msg)

    def _on_bus_eos(self, bus: Gst.Bus, message: Gst.Message) -> None:
        logger.debug("GStreamer EOS received")
