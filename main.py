"""
WhisperTypist - Audio recording, transcription, and automated typing application.

This application provides a GUI for recording audio, transcribing it using
OpenAI's Whisper model, and automatically typing the transcribed text.
"""

import logging
import threading
import wave
from pathlib import Path
from typing import Optional

import pyaudio
from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.utils import get_color_from_hex

from audio_transcriber import transcribe
from keyboard_typer import type_text, type_text_init

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('whispertypist.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class RecordApp(App):
    """
    Main application for WhisperTypist.

    Provides a GUI with start/stop buttons for audio recording,
    automatic transcription, and keyboard typing automation.
    """

    # Audio configuration constants
    CHUNK = 1024
    FORMAT = pyaudio.paInt16
    CHANNELS = 2
    RATE = 44100
    OUTPUT_FILENAME = 'output.wav'

    def __init__(self, **kwargs):
        """Initialize the RecordApp with default settings."""
        super().__init__(**kwargs)
        self.is_recording = False
        self.record_thread: Optional[threading.Thread] = None
        self.recording_lock = threading.Lock()

    def build(self) -> BoxLayout:
        """
        Builds and returns the main UI layout.

        Returns:
            BoxLayout containing start and stop recording buttons
        """
        # Set background color
        Window.clearcolor = get_color_from_hex('#101216')

        layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        self.start_button = Button(
            text='Start Recording',
            background_normal='',
            background_color=get_color_from_hex('#007ACC'),
            color=get_color_from_hex('#FFFFFF'),
            size_hint=(1, 0.2),
            font_size='50sp'
        )
        self.stop_button = Button(
            text='Stop Recording',
            background_normal='',
            background_color=get_color_from_hex('#D32F2F'),
            color=get_color_from_hex('#FFFFFF'),
            disabled=True,
            size_hint=(1, 0.2),
            font_size='50sp'
        )

        self.start_button.bind(on_press=self.start_recording)
        self.stop_button.bind(on_press=self.stop_recording)

        layout.add_widget(self.start_button)
        layout.add_widget(self.stop_button)

        return layout

    def start_recording(self, instance) -> None:
        """
        Start audio recording in a separate thread.

        Args:
            instance: The button instance that triggered this event
        """
        with self.recording_lock:
            if self.is_recording:
                logger.warning("Recording already in progress")
                return

            logger.info("Starting audio recording")
            self.is_recording = True
            self.start_button.disabled = True
            self.stop_button.disabled = False
            self.record_thread = threading.Thread(target=self.record, daemon=True)
            self.record_thread.start()

    def stop_recording(self, instance) -> None:
        """
        Stop audio recording.

        Args:
            instance: The button instance that triggered this event
        """
        with self.recording_lock:
            if not self.is_recording:
                logger.warning("No recording in progress")
                return

            logger.info("Stopping audio recording")
            self.is_recording = False
            self.start_button.disabled = False
            self.stop_button.disabled = True

    def record(self) -> None:
        """
        Record audio, transcribe it, and type the result.

        This method runs in a separate thread and handles the complete workflow:
        1. Record audio from the microphone
        2. Save to WAV file
        3. Transcribe using Whisper
        4. Type the transcribed text

        Raises:
            Exception: Any exception during recording, transcription, or typing
        """
        p: Optional[pyaudio.PyAudio] = None
        stream: Optional[pyaudio.Stream] = None
        wf: Optional[wave.Wave_write] = None

        try:
            # Initialize PyAudio
            p = pyaudio.PyAudio()
            logger.debug(f"PyAudio initialized with {p.get_device_count()} audio devices")

            # Open audio stream
            stream = p.open(
                format=self.FORMAT,
                channels=self.CHANNELS,
                rate=self.RATE,
                input=True,
                frames_per_buffer=self.CHUNK
            )
            logger.info("Audio stream opened successfully")

            # Open WAV file for writing
            output_path = Path(self.OUTPUT_FILENAME)
            wf = wave.open(str(output_path), 'wb')
            wf.setnchannels(self.CHANNELS)
            wf.setsampwidth(p.get_sample_size(self.FORMAT))
            wf.setframerate(self.RATE)
            logger.info(f"Writing audio to {output_path}")

            # Record audio frames
            logger.info("Recording audio...")
            frame_count = 0
            while self.is_recording:
                try:
                    data = stream.read(self.CHUNK, exception_on_overflow=False)
                    wf.writeframes(data)
                    frame_count += 1
                except IOError as e:
                    logger.warning(f"Audio buffer overflow: {e}")
                    continue

            logger.info(f"Recording stopped. Captured {frame_count} frames "
                       f"({frame_count * self.CHUNK / self.RATE:.2f} seconds)")

        except Exception as e:
            logger.error(f"Error during audio recording: {e}", exc_info=True)
            raise

        finally:
            # Clean up resources in reverse order of creation
            if stream is not None:
                try:
                    stream.stop_stream()
                    stream.close()
                    logger.debug("Audio stream closed")
                except Exception as e:
                    logger.error(f"Error closing stream: {e}")

            if p is not None:
                try:
                    p.terminate()
                    logger.debug("PyAudio terminated")
                except Exception as e:
                    logger.error(f"Error terminating PyAudio: {e}")

            if wf is not None:
                try:
                    wf.close()
                    logger.debug("WAV file closed")
                except Exception as e:
                    logger.error(f"Error closing WAV file: {e}")

        # Transcribe and type the result
        try:
            logger.info("Starting transcription...")
            text_to_type = transcribe(self.OUTPUT_FILENAME)

            if not text_to_type or not text_to_type.strip():
                logger.warning("Transcription returned empty text")
                return

            logger.info(f"Transcription successful: {len(text_to_type)} characters")
            logger.info("Typing transcribed text...")
            type_text(text_to_type)
            logger.info("Text typed successfully")

        except Exception as e:
            logger.error(f"Error during transcription or typing: {e}", exc_info=True)
            # Don't re-raise - we want to keep the app running


def main() -> None:
    """Main entry point for the WhisperTypist application."""
    try:
        logger.info("WhisperTypist starting...")
        logger.info("Initializing keyboard typing system...")
        type_text_init()
        logger.info("Initialization complete. Starting GUI...")
        RecordApp().run()
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
    except Exception as e:
        logger.critical(f"Fatal error: {e}", exc_info=True)
        raise


if __name__ == '__main__':
    main()
