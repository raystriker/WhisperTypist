"""
IBus input method engine for WhisperTypist.

This is the core integration point with GNOME. By implementing an IBus engine,
transcribed text is delivered through the standard input method framework —
the same mechanism used for CJK input. This works on both Wayland and X11
without any injection hacks (no ydotool, no sudo, no uinput).

Usage:
    Registered with ibus-daemon. When the user switches to the WhisperTypist
    input method (Super+Space or via IBus preferences), key events flow through
    this engine. A configurable hotkey (default: Ctrl+Alt+Space) toggles
    recording on/off.
"""

import logging
import threading
from typing import Optional

import gi

gi.require_version("IBus", "1.0")
from gi.repository import GLib, IBus

from whispertypist import IBUS_ENGINE_NAME
from whispertypist.audio_recorder import AudioRecorder
from whispertypist.transcriber import transcribe

logger = logging.getLogger(__name__)


class WhisperTypistEngine(IBus.Engine):
    """IBus engine that records speech and commits transcribed text.

    State machine:
        IDLE → (hotkey pressed) → RECORDING → (hotkey pressed) → TRANSCRIBING → IDLE
                                                                  commits text ↑
    """

    __gtype_name__ = "WhisperTypistEngine"

    def __init__(self) -> None:
        super().__init__()
        self._recorder = AudioRecorder()
        self._state: str = "idle"  # idle | recording | transcribing
        self._lock = threading.Lock()

        # Configuration — will be loaded from GSettings in production
        self._model_name = "openai/whisper-medium"
        self._language: Optional[str] = None

    # ------------------------------------------------------------------
    # IBus Engine interface
    # ------------------------------------------------------------------

    def do_process_key_event(
        self, keyval: int, keycode: int, state: int
    ) -> bool:
        """Handle key events. Returns True if the event is consumed."""
        # Only handle key press, not release
        if state & IBus.ModifierType.RELEASE_MASK:
            return False

        # Hotkey: Ctrl + Alt + Space
        is_ctrl = bool(state & IBus.ModifierType.CONTROL_MASK)
        is_alt = bool(state & IBus.ModifierType.MOD1_MASK)

        if is_ctrl and is_alt and keyval == IBus.KEY_space:
            self._toggle_recording()
            return True

        # Pass all other keys through to the application
        return False

    def do_focus_in(self) -> None:
        logger.debug("Engine focus in")

    def do_focus_out(self) -> None:
        logger.debug("Engine focus out")
        # If recording when losing focus, keep going — user may be dictating
        # into a different field after switching focus.

    def do_enable(self) -> None:
        logger.info("WhisperTypist engine enabled")

    def do_disable(self) -> None:
        logger.info("WhisperTypist engine disabled")
        # Stop any in-progress recording
        if self._state == "recording":
            self._stop_and_transcribe()

    def do_reset(self) -> None:
        logger.debug("Engine reset")

    # ------------------------------------------------------------------
    # Recording and transcription
    # ------------------------------------------------------------------

    def _toggle_recording(self) -> None:
        with self._lock:
            if self._state == "idle":
                self._start_recording()
            elif self._state == "recording":
                self._stop_and_transcribe()
            # If transcribing, ignore the keypress (still processing)

    def _start_recording(self) -> None:
        try:
            self._recorder.start(on_error=self._on_recording_error)
            self._state = "recording"
            self._update_auxiliary_text("Recording...")
            logger.info("Recording started via IBus engine")
        except RuntimeError as e:
            logger.error("Failed to start recording: %s", e)
            self._update_auxiliary_text(f"Error: {e}")

    def _stop_and_transcribe(self) -> None:
        self._state = "transcribing"
        self._update_auxiliary_text("Transcribing...")

        wav_path = self._recorder.stop()
        if wav_path is None:
            self._state = "idle"
            self._hide_auxiliary_text()
            return

        # Run transcription in a thread to avoid blocking IBus
        thread = threading.Thread(
            target=self._transcribe_and_commit,
            args=(wav_path,),
            daemon=True,
        )
        thread.start()

    def _transcribe_and_commit(self, wav_path) -> None:
        """Transcribe audio and commit text to the focused application."""
        try:
            text = transcribe(
                wav_path,
                model_name=self._model_name,
                language=self._language,
            )

            if text and text.strip():
                # Schedule commit_text on the main thread via GLib
                GLib.idle_add(self._commit_transcription, text.strip())
            else:
                logger.warning("Transcription returned empty text")
                GLib.idle_add(self._update_auxiliary_text, "No speech detected")
                GLib.timeout_add(2000, self._hide_auxiliary_text)

        except Exception as e:
            logger.error("Transcription failed: %s", e, exc_info=True)
            GLib.idle_add(self._update_auxiliary_text, f"Error: {e}")
            GLib.timeout_add(3000, self._hide_auxiliary_text)

        finally:
            with self._lock:
                self._state = "idle"

            # Clean up temp file
            try:
                wav_path.unlink(missing_ok=True)
            except OSError:
                pass

    def _commit_transcription(self, text: str) -> bool:
        """Commit transcribed text to the application. Runs on main thread."""
        ibus_text = IBus.Text.new_from_string(text)
        self.commit_text(ibus_text)
        self._hide_auxiliary_text()
        logger.info("Committed %d characters via IBus", len(text))
        return False  # Remove from GLib idle

    def _update_auxiliary_text(self, msg: str) -> bool:
        """Show status in the IBus auxiliary text area."""
        text = IBus.Text.new_from_string(msg)
        self.update_auxiliary_text(text, True)
        return False

    def _hide_auxiliary_text(self) -> bool:
        self.hide_auxiliary_text()
        return False

    def _on_recording_error(self, error_msg: str) -> None:
        logger.error("Recording error: %s", error_msg)
        with self._lock:
            self._state = "idle"
        GLib.idle_add(self._update_auxiliary_text, f"Mic error: {error_msg}")
        GLib.timeout_add(3000, self._hide_auxiliary_text)


# -----------------------------------------------------------------------
# IBus component registration
# -----------------------------------------------------------------------

_COMPONENT_XML = f"""\
<component>
  <name>org.whispertypist.IBus</name>
  <description>WhisperTypist Speech-to-Text</description>
  <exec>/usr/libexec/whispertypist-ibus-engine</exec>
  <version>2.0.0</version>
  <author>WhisperTypist Contributors</author>
  <license>MIT</license>
  <homepage>https://github.com/raystriker/WhisperTypist</homepage>
  <textdomain>whispertypist</textdomain>
  <engines>
    <engine>
      <name>{IBUS_ENGINE_NAME}</name>
      <longname>WhisperTypist</longname>
      <description>Speech-to-text via OpenAI Whisper</description>
      <language>other</language>
      <license>MIT</license>
      <author>WhisperTypist Contributors</author>
      <icon>org.whispertypist.WhisperTypist</icon>
      <layout>default</layout>
      <rank>0</rank>
      <symbol>WT</symbol>
      <setup>/usr/bin/whispertypist-preferences</setup>
    </engine>
  </engines>
</component>
"""


def run_ibus_engine() -> None:
    """Main entry point for the IBus engine process.

    Called by the /usr/libexec/whispertypist-ibus-engine launcher script.
    Registers the engine factory with ibus-daemon and enters the main loop.
    """
    IBus.init()
    bus = IBus.Bus()

    if not bus.is_connected():
        logger.error("Cannot connect to IBus daemon")
        return

    factory = IBus.Factory.new(bus.get_connection())
    factory.add_engine(
        IBUS_ENGINE_NAME,
        GLib.type_from_name("WhisperTypistEngine"),
    )

    component = IBus.Component.new_from_xml_node(
        IBus.XML.parse_buffer(_COMPONENT_XML)
    )
    bus.register_component(component)

    logger.info("WhisperTypist IBus engine registered, entering main loop")

    mainloop = GLib.MainLoop()
    try:
        mainloop.run()
    except KeyboardInterrupt:
        logger.info("IBus engine interrupted")
    finally:
        mainloop.quit()
