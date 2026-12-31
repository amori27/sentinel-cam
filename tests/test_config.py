import os
import unittest
from unittest.mock import patch

from sentinel_cam.config import Config


class TestConfig(unittest.TestCase):

    @patch.dict(
        os.environ,
        {
            "TELEGRAM_TOKEN": "test_token",
            "TELEGRAM_CHAT_ID": "test_chat_id",
            "RECORDINGS_DIR": "test_recordings",
            "LOG_FILE": "test_log.txt",
            "FILE_RETENTION_DAYS": "5",
            "MOTION_THRESHOLD": "1500",
            "DETECTION_ALGORITHM": "MOG2",
            "VIDEO_FPS": "15",
            "PHOTO_QUALITY": "80",
            "GIF_DURATION_SECONDS": "3",
            "ALERT_DELAY_SECONDS": "2.0",
            "OFF_DELAY_SECONDS": "10.0",
            "ENABLE_VIDEO": "off",
            "ENABLE_AUDIO": "off",
            "PRIVACY_INDICATOR": "off",
        },
    )
    def test_config_load_and_validation(self):
        config = Config()

        # Check values
        self.assertEqual(config.TELEGRAM_TOKEN, "test_token")
        self.assertEqual(config.TELEGRAM_CHAT_ID, "test_chat_id")
        self.assertEqual(config.RECORDINGS_DIR, "test_recordings")
        self.assertEqual(config.LOG_FILE, "test_log.txt")
        self.assertEqual(config.FILE_RETENTION_DAYS, 5)
        self.assertEqual(config.MOTION_THRESHOLD, 1500)
        self.assertEqual(config.DETECTION_ALGORITHM, "MOG2")
        self.assertEqual(config.VIDEO_FPS, 15)
        self.assertEqual(config.PHOTO_QUALITY, 80)
        self.assertEqual(config.GIF_DURATION_SECONDS, 3)
        self.assertEqual(config.ALERT_DELAY_SECONDS, 2.0)
        self.assertEqual(config.OFF_DELAY_SECONDS, 10.0)
        self.assertFalse(config.ENABLE_VIDEO)
        self.assertFalse(config.ENABLE_AUDIO)
        self.assertFalse(config.PRIVACY_INDICATOR)

        # Validate
        self.assertTrue(config.validate())

    @patch.dict(os.environ, {"TELEGRAM_TOKEN": "", "TELEGRAM_CHAT_ID": "test_chat_id"})
    def test_validation_fails_on_missing_token(self):
        config = Config()
        self.assertFalse(config.validate())

    @patch.dict(os.environ, {"TELEGRAM_TOKEN": "test_token", "TELEGRAM_CHAT_ID": ""})
    def test_validation_fails_on_missing_chat_id(self):
        config = Config()
        self.assertFalse(config.validate())

    @patch.dict(os.environ, {"DETECTION_ALGORITHM": "INVALID_ALG"})
    def test_invalid_algorithm_fallback(self):
        config = Config()
        self.assertEqual(config.DETECTION_ALGORITHM, "KNN")
