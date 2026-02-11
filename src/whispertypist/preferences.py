"""
GTK4 / libadwaita preferences window for WhisperTypist.

Provides a native GNOME settings UI for configuring the Whisper model,
language, audio device, and keyboard shortcuts.
"""

import logging

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk

from whispertypist import APP_ID

logger = logging.getLogger(__name__)

WHISPER_MODELS = [
    ("openai/whisper-tiny", "Tiny (~39M params, fastest)"),
    ("openai/whisper-base", "Base (~74M params)"),
    ("openai/whisper-small", "Small (~244M params)"),
    ("openai/whisper-medium", "Medium (~769M params, recommended)"),
    ("openai/whisper-large-v3", "Large v3 (~1.5B params, most accurate)"),
]

LANGUAGES = [
    ("", "Auto-detect"),
    ("en", "English"),
    ("es", "Spanish"),
    ("fr", "French"),
    ("de", "German"),
    ("it", "Italian"),
    ("pt", "Portuguese"),
    ("nl", "Dutch"),
    ("ja", "Japanese"),
    ("zh", "Chinese"),
    ("ko", "Korean"),
    ("ru", "Russian"),
    ("ar", "Arabic"),
    ("hi", "Hindi"),
]


class WhisperTypistPreferences(Adw.Application):
    """Standalone preferences application."""

    def __init__(self) -> None:
        super().__init__(
            application_id=f"{APP_ID}.Preferences",
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self._settings: Gio.Settings | None = None

    def do_activate(self) -> None:
        win = self._build_window()
        win.present()

    def _build_window(self) -> Adw.PreferencesWindow:
        window = Adw.PreferencesWindow(
            title="WhisperTypist Preferences",
            application=self,
        )
        window.set_default_size(600, 500)

        # --- Model page ---
        model_page = Adw.PreferencesPage(
            title="Model",
            icon_name="applications-science-symbolic",
        )

        model_group = Adw.PreferencesGroup(
            title="Whisper Model",
            description="Choose the speech recognition model. Larger models are "
            "more accurate but use more memory and are slower.",
        )

        self._model_row = Adw.ComboRow(title="Model")
        model_strings = Gtk.StringList()
        for _, label in WHISPER_MODELS:
            model_strings.append(label)
        self._model_row.set_model(model_strings)
        self._model_row.set_selected(3)  # Default to medium
        model_group.add(self._model_row)

        model_page.add(model_group)

        # --- Language group ---
        lang_group = Adw.PreferencesGroup(
            title="Language",
            description="Set the spoken language, or leave on auto-detect.",
        )

        self._lang_row = Adw.ComboRow(title="Language")
        lang_strings = Gtk.StringList()
        for _, label in LANGUAGES:
            lang_strings.append(label)
        self._lang_row.set_model(lang_strings)
        self._lang_row.set_selected(0)
        lang_group.add(self._lang_row)

        model_page.add(lang_group)
        window.add(model_page)

        # --- Audio page ---
        audio_page = Adw.PreferencesPage(
            title="Audio",
            icon_name="audio-input-microphone-symbolic",
        )

        audio_group = Adw.PreferencesGroup(
            title="Recording",
            description="Audio capture settings. Uses PipeWire via GStreamer.",
        )

        self._sample_rate_row = Adw.ComboRow(title="Sample Rate")
        rate_strings = Gtk.StringList()
        for rate in ["16000 Hz (recommended for Whisper)", "44100 Hz", "48000 Hz"]:
            rate_strings.append(rate)
        self._sample_rate_row.set_model(rate_strings)
        self._sample_rate_row.set_selected(0)
        audio_group.add(self._sample_rate_row)

        audio_page.add(audio_group)
        window.add(audio_page)

        # --- Shortcuts page ---
        shortcuts_page = Adw.PreferencesPage(
            title="Shortcuts",
            icon_name="preferences-desktop-keyboard-shortcuts-symbolic",
        )

        shortcut_group = Adw.PreferencesGroup(
            title="Keyboard Shortcuts",
            description="Global hotkeys for controlling recording.",
        )

        hotkey_row = Adw.ActionRow(
            title="Toggle Recording",
            subtitle="Ctrl + Alt + Space (when IBus engine is active)",
        )
        shortcut_group.add(hotkey_row)

        gnome_shortcut_row = Adw.ActionRow(
            title="GNOME Custom Shortcut",
            subtitle='Run: dbus-send --session --type=method_call '
            '--dest=org.whispertypist.Service '
            '/org/whispertypist/Service '
            'org.whispertypist.Service.ToggleRecording',
        )
        gnome_shortcut_row.set_subtitle_lines(3)
        shortcut_group.add(gnome_shortcut_row)

        shortcuts_page.add(shortcut_group)
        window.add(shortcuts_page)

        # --- About page ---
        about_page = Adw.PreferencesPage(
            title="About",
            icon_name="help-about-symbolic",
        )

        about_group = Adw.PreferencesGroup()

        about_row = Adw.ActionRow(
            title="WhisperTypist",
            subtitle="Speech-to-text for GNOME, powered by OpenAI Whisper.\n"
            "Text is delivered via IBus — works natively on Wayland.",
        )
        about_row.set_subtitle_lines(3)
        about_group.add(about_row)

        version_row = Adw.ActionRow(
            title="Version",
            subtitle="2.0.0",
        )
        about_group.add(version_row)

        about_page.add(about_group)
        window.add(about_page)

        return window


def run_preferences() -> None:
    """Entry point for the preferences application."""
    app = WhisperTypistPreferences()
    app.run(None)
