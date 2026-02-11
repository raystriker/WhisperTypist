"""
D-Bus background service for WhisperTypist.

Exposes recording/transcription control over the session bus. This allows
the GNOME Shell extension, keyboard shortcuts, and other clients to control
WhisperTypist without needing to use the IBus engine directly.

Bus name: org.whispertypist.Service
Object:   /org/whispertypist/Service

This service can be auto-started via D-Bus activation when any client calls
a method on the bus name.
"""

import logging
import os
import threading
from pathlib import Path
from typing import Optional

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")
from gi.repository import Gio, GLib

from whispertypist import DBUS_NAME, DBUS_PATH
from whispertypist.audio_recorder import AudioRecorder
from whispertypist.transcriber import transcribe

logger = logging.getLogger(__name__)

INTERFACE_XML = f"""\
<node>
  <interface name="{DBUS_NAME}">
    <method name="StartRecording">
      <arg direction="out" type="b" name="success"/>
    </method>
    <method name="StopRecording">
      <arg direction="out" type="s" name="transcribed_text"/>
    </method>
    <method name="ToggleRecording">
      <arg direction="out" type="s" name="new_state"/>
    </method>
    <method name="Cancel">
    </method>
    <method name="GetState">
      <arg direction="out" type="s" name="state"/>
    </method>
    <method name="Quit">
    </method>
    <signal name="StateChanged">
      <arg type="s" name="state"/>
    </signal>
    <signal name="TranscriptionComplete">
      <arg type="s" name="text"/>
    </signal>
    <signal name="Error">
      <arg type="s" name="message"/>
    </signal>
    <property name="State" type="s" access="read"/>
    <property name="ModelName" type="s" access="readwrite"/>
    <property name="Language" type="s" access="readwrite"/>
  </interface>
</node>
"""


class WhisperTypistDBusService:
    """D-Bus service providing recording and transcription control."""

    def __init__(self) -> None:
        self._recorder = AudioRecorder()
        self._state = "idle"  # idle | recording | transcribing
        self._lock = threading.Lock()
        self._mainloop: Optional[GLib.MainLoop] = None
        self._connection: Optional[Gio.DBusConnection] = None
        self._registration_id: int = 0

        # Configuration
        self._model_name = "openai/whisper-medium"
        self._language = ""

        self._node_info = Gio.DBusNodeInfo.new_for_xml(INTERFACE_XML)

    def run(self) -> None:
        """Start the service and enter the main loop."""
        self._mainloop = GLib.MainLoop()

        Gio.bus_own_name(
            Gio.BusType.SESSION,
            DBUS_NAME,
            Gio.BusNameOwnerFlags.NONE,
            self._on_bus_acquired,
            self._on_name_acquired,
            self._on_name_lost,
        )

        logger.info("WhisperTypist D-Bus service starting")
        try:
            self._mainloop.run()
        except KeyboardInterrupt:
            logger.info("Service interrupted")
        finally:
            self._mainloop.quit()

    # ------------------------------------------------------------------
    # Bus lifecycle
    # ------------------------------------------------------------------

    def _on_bus_acquired(
        self, connection: Gio.DBusConnection, name: str
    ) -> None:
        logger.info("D-Bus connection acquired for %s", name)
        self._connection = connection

        self._registration_id = connection.register_object(
            DBUS_PATH,
            self._node_info.interfaces[0],
            self._handle_method_call,
            self._handle_get_property,
            self._handle_set_property,
        )

    def _on_name_acquired(
        self, connection: Gio.DBusConnection, name: str
    ) -> None:
        logger.info("D-Bus name acquired: %s", name)

    def _on_name_lost(
        self, connection: Gio.DBusConnection, name: str
    ) -> None:
        logger.warning("D-Bus name lost: %s", name)
        if self._mainloop:
            self._mainloop.quit()

    # ------------------------------------------------------------------
    # Method dispatch
    # ------------------------------------------------------------------

    def _handle_method_call(
        self,
        connection: Gio.DBusConnection,
        sender: str,
        object_path: str,
        interface_name: str,
        method_name: str,
        parameters: GLib.Variant,
        invocation: Gio.DBusMethodInvocation,
    ) -> None:
        try:
            if method_name == "StartRecording":
                success = self._start_recording()
                invocation.return_value(GLib.Variant("(b)", (success,)))

            elif method_name == "StopRecording":
                text = self._stop_and_transcribe_sync()
                invocation.return_value(GLib.Variant("(s)", (text,)))

            elif method_name == "ToggleRecording":
                new_state = self._toggle()
                invocation.return_value(GLib.Variant("(s)", (new_state,)))

            elif method_name == "Cancel":
                self._cancel()
                invocation.return_value(None)

            elif method_name == "GetState":
                invocation.return_value(GLib.Variant("(s)", (self._state,)))

            elif method_name == "Quit":
                invocation.return_value(None)
                if self._mainloop:
                    GLib.idle_add(self._mainloop.quit)

            else:
                invocation.return_dbus_error(
                    "org.freedesktop.DBus.Error.UnknownMethod",
                    f"Unknown method: {method_name}",
                )
        except Exception as e:
            logger.error("Method %s failed: %s", method_name, e, exc_info=True)
            invocation.return_dbus_error(
                "org.whispertypist.Error",
                str(e),
            )

    def _handle_get_property(
        self,
        connection: Gio.DBusConnection,
        sender: str,
        object_path: str,
        interface_name: str,
        property_name: str,
    ) -> GLib.Variant:
        if property_name == "State":
            return GLib.Variant("s", self._state)
        elif property_name == "ModelName":
            return GLib.Variant("s", self._model_name)
        elif property_name == "Language":
            return GLib.Variant("s", self._language)
        return None

    def _handle_set_property(
        self,
        connection: Gio.DBusConnection,
        sender: str,
        object_path: str,
        interface_name: str,
        property_name: str,
        value: GLib.Variant,
    ) -> bool:
        if property_name == "ModelName":
            self._model_name = value.get_string()
            logger.info("Model changed to: %s", self._model_name)
            return True
        elif property_name == "Language":
            self._language = value.get_string()
            logger.info("Language changed to: %s", self._language)
            return True
        return False

    # ------------------------------------------------------------------
    # Business logic
    # ------------------------------------------------------------------

    def _set_state(self, state: str) -> None:
        self._state = state
        self._emit_signal("StateChanged", GLib.Variant("(s)", (state,)))

    def _emit_signal(self, name: str, parameters: GLib.Variant) -> None:
        if self._connection:
            self._connection.emit_signal(
                None, DBUS_PATH, DBUS_NAME, name, parameters
            )

    def _start_recording(self) -> bool:
        with self._lock:
            if self._state != "idle":
                return False
            try:
                self._recorder.start(on_error=self._on_recording_error)
                self._set_state("recording")
                return True
            except RuntimeError as e:
                logger.error("Failed to start recording: %s", e)
                self._emit_signal("Error", GLib.Variant("(s)", (str(e),)))
                return False

    def _toggle(self) -> str:
        with self._lock:
            current = self._state

        if current == "idle":
            self._start_recording()
            return self._state
        elif current == "recording":
            # Run transcription in background, return immediately
            threading.Thread(
                target=self._stop_and_transcribe_async,
                daemon=True,
            ).start()
            return "transcribing"
        return current

    def _stop_and_transcribe_sync(self) -> str:
        """Stop recording and block until transcription is complete."""
        wav_path = self._recorder.stop()
        if wav_path is None:
            return ""

        self._set_state("transcribing")

        try:
            text = transcribe(
                wav_path,
                model_name=self._model_name,
                language=self._language if self._language else None,
            )
            text = text.strip() if text else ""
            self._emit_signal(
                "TranscriptionComplete", GLib.Variant("(s)", (text,))
            )
            return text

        except Exception as e:
            logger.error("Transcription failed: %s", e, exc_info=True)
            self._emit_signal("Error", GLib.Variant("(s)", (str(e),)))
            return ""

        finally:
            self._set_state("idle")
            try:
                wav_path.unlink(missing_ok=True)
            except OSError:
                pass

    def _stop_and_transcribe_async(self) -> None:
        """Stop recording and transcribe in background."""
        self._stop_and_transcribe_sync()

    def _cancel(self) -> None:
        with self._lock:
            if self._state == "recording":
                path = self._recorder.stop()
                if path:
                    try:
                        path.unlink(missing_ok=True)
                    except OSError:
                        pass
                self._set_state("idle")

    def _on_recording_error(self, error_msg: str) -> None:
        logger.error("Recording error: %s", error_msg)
        with self._lock:
            self._state = "idle"
        GLib.idle_add(
            self._emit_signal, "Error", GLib.Variant("(s)", (error_msg,))
        )


def run_dbus_service() -> None:
    """Entry point for the D-Bus service daemon."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    )
    service = WhisperTypistDBusService()
    service.run()
