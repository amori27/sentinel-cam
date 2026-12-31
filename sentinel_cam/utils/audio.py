import logging
import threading
import time
import wave
from typing import List, Optional

try:
    import pyaudio

    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False
    pyaudio = None

logger = logging.getLogger("sentinel_cam.audio")


class AudioRecorder(threading.Thread):
    """Asynchronous thread for recording microphone audio input to a WAV file."""

    def __init__(self, path: str, rate: int = 44100, channels: int = 1, chunk: int = 1024):
        super().__init__(daemon=True)
        self.path = path
        self.rate = rate
        self.channels = channels
        self.chunk = chunk
        self.running = True
        self.frames: List[bytes] = []
        self.start_time = 0.0
        self.duration = 0.0
        self._audio: Optional[pyaudio.PyAudio] = None
        self._stream: Optional[pyaudio.Stream] = None

    def run(self) -> None:
        if not PYAUDIO_AVAILABLE or pyaudio is None:
            logger.warning("Audio recording skipped: PyAudio is not installed.")
            return

        self.start_time = time.time()
        logger.info(f"Starting audio recording: {self.path}")

        try:
            self._audio = pyaudio.PyAudio()
            # Ensure there is at least one input device
            try:
                device_count = self._audio.get_device_count()
                if device_count == 0:
                    logger.error("No audio input devices found.")
                    self._audio.terminate()
                    return
            except Exception as e:
                logger.error(f"Error checking audio devices: {e}")
                self._audio.terminate()
                return

            self._stream = self._audio.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.rate,
                input=True,
                frames_per_buffer=self.chunk,
            )

            while self.running:
                try:
                    data = self._stream.read(self.chunk, exception_on_overflow=False)
                    if data:
                        self.frames.append(data)
                except Exception as e:
                    logger.error(f"Error reading audio stream: {e}")
                    break

            # Stop and close the stream safely
            self._stream.stop_stream()
            self._stream.close()
            self._audio.terminate()

            # Save frames as WAV file
            with wave.open(self.path, "wb") as wf:
                wf.setnchannels(self.channels)
                wf.setsampwidth(self._audio.get_sample_size(pyaudio.paInt16))
                wf.setframerate(self.rate)
                wf.writeframes(b"".join(self.frames))

            self.duration = time.time() - self.start_time
            logger.info(f"Audio recording saved: {self.path} ({self.duration:.1f}s)")

        except Exception as e:
            logger.error(f"Unhandled exception in audio recording thread: {e}")
            if self._stream:
                try:
                    self._stream.close()
                except Exception:
                    pass
            if self._audio:
                try:
                    self._audio.terminate()
                except Exception:
                    pass

    def stop(self) -> None:
        """Stops the audio recording thread and joins it."""
        self.running = False
        self.join(timeout=2.0)
