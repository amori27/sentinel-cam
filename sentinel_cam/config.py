import logging
import os
from typing import Optional

from dotenv import load_dotenv

# Try importing pyaudio safely
try:
    import pyaudio

    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False
    pyaudio = None

# Set up simple logging for early config checks
logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(levelname)s: %(message)s")
logger = logging.getLogger("sentinel_cam.config")


class Config:
    """Configuration class for SentinelCam. Loads, validates, and stores settings."""

    def __init__(self, dotenv_path: Optional[str] = None):
        if dotenv_path:
            load_dotenv(dotenv_path)
        else:
            load_dotenv()

        self.TELEGRAM_TOKEN: str = os.getenv("TELEGRAM_TOKEN", "")
        self.TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")

        self.RECORDINGS_DIR: str = os.getenv("RECORDINGS_DIR", "recordings")
        self.LOG_FILE: str = os.getenv("LOG_FILE", "security_log.txt")
        self.FILE_RETENTION_DAYS: int = int(os.getenv("FILE_RETENTION_DAYS", "7"))

        # Motion detection settings
        self.MOTION_THRESHOLD: int = int(os.getenv("MOTION_THRESHOLD", "2500"))
        self.DETECTION_ALGORITHM: str = os.getenv("DETECTION_ALGORITHM", "KNN").upper()
        if self.DETECTION_ALGORITHM not in ("MOG2", "KNN"):
            logger.warning("Unsupported detection algorithm. Defaulting to KNN.")
            self.DETECTION_ALGORITHM = "KNN"

        self.VIDEO_FPS: int = int(os.getenv("VIDEO_FPS", "20"))
        self.PHOTO_QUALITY: int = int(os.getenv("PHOTO_QUALITY", "90"))
        self.GIF_DURATION_SECONDS: int = int(os.getenv("GIF_DURATION_SECONDS", "5"))

        self.ALERT_DELAY_SECONDS: float = float(os.getenv("ALERT_DELAY_SECONDS", "1.5"))
        self.OFF_DELAY_SECONDS: float = float(os.getenv("OFF_DELAY_SECONDS", "30.0"))

        # Modules activation
        self.ENABLE_VIDEO: bool = os.getenv("ENABLE_VIDEO", "on").lower() in (
            "on",
            "true",
            "yes",
            "1",
        )
        enable_audio_env = os.getenv("ENABLE_AUDIO", "on").lower() in ("on", "true", "yes", "1")
        self.ENABLE_AUDIO: bool = enable_audio_env and PYAUDIO_AVAILABLE

        if enable_audio_env and not PYAUDIO_AVAILABLE:
            logger.warning(
                "Audio recording was requested, but 'pyaudio' is not installed or available. Audio disabled."
            )

        self.PRIVACY_INDICATOR: bool = os.getenv("PRIVACY_INDICATOR", "on").lower() in (
            "on",
            "true",
            "yes",
            "1",
        )

        # Audio device parameters
        if PYAUDIO_AVAILABLE and pyaudio:
            self.AUDIO_FORMAT = pyaudio.paInt16
        else:
            self.AUDIO_FORMAT = 0x00000002  # Equivalent to paInt16 value fallback

        self.CHANNELS: int = int(os.getenv("AUDIO_CHANNELS", "1"))
        self.RATE: int = int(os.getenv("AUDIO_RATE", "44100"))
        self.CHUNK: int = int(os.getenv("AUDIO_CHUNK", "1024"))
        self.AUDIO_BITRATE: int = int(os.getenv("AUDIO_BITRATE", "128000"))

        # Custom camera stream (could be RTSP URL or camera index)
        self.CAMERA_SOURCE = os.getenv("CAMERA_SOURCE", "0")
        try:
            self.CAMERA_SOURCE = int(self.CAMERA_SOURCE)
        except ValueError:
            pass  # It's a string, likely an RTSP URL or file path

    def validate(self) -> bool:
        """Validates critical configurations. Returns True if valid, else False."""
        if not self.TELEGRAM_TOKEN:
            logger.error("TELEGRAM_TOKEN is missing. Please check your .env file.")
            return False
        if not self.TELEGRAM_CHAT_ID:
            logger.error("TELEGRAM_CHAT_ID is missing. Please check your .env file.")
            return False
        return True
