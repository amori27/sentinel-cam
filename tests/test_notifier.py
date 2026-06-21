import unittest
from unittest.mock import patch, MagicMock
from sentinel_cam.notifier.telegram import TelegramNotifier, URL_REGEX


class TestTelegramNotifier(unittest.TestCase):

    def setUp(self):
        self.token = "123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ"
        self.chat_id = "987654321"
        self.notifier = TelegramNotifier(self.token, self.chat_id)

    @patch("requests.post")
    def test_send_message_success(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_post.return_value = mock_response

        success = self.notifier.send_message("Hello Test", parse_mode="Markdown")
        
        self.assertTrue(success)
        mock_post.assert_called_once_with(
            f"https://api.telegram.org/bot{self.token}/sendMessage",
            json={"chat_id": self.chat_id, "text": "Hello Test", "parse_mode": "Markdown"},
            timeout=10.0
        )

    @patch("requests.post")
    def test_send_message_failure(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.text = "Bad Request"
        mock_post.return_value = mock_response

        success = self.notifier.send_message("Fail Test")
        
        self.assertFalse(success)

    @patch("os.path.exists")
    @patch("os.path.getsize")
    @patch("requests.post")
    def test_send_file_success(self, mock_post, mock_getsize, mock_exists):
        mock_exists.return_value = True
        mock_getsize.return_value = 1024 * 1024  # 1MB
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_post.return_value = mock_response

        # Mock open
        with patch("builtins.open", unittest.mock.mock_open(read_data=b"data")) as mock_file:
            success = self.notifier.send_file("dummy_path.jpg", caption="Snapshot")
            self.assertTrue(success)
            mock_file.assert_called_once_with("dummy_path.jpg", "rb")

    def test_url_regex(self):
        valid_urls = [
            "rtsp://192.168.1.100:554/stream1",
            "http://example.com/live/stream.m3u8",
            "https://stream.server.io/feed",
            "rtmp://localhost/live/app"
        ]
        invalid_urls = [
            "rtsp:192.168.1.100",
            "/local/file/path.mp4",
            "just_some_random_text",
            "http:example.com"
        ]

        for url in valid_urls:
            self.assertTrue(bool(URL_REGEX.match(url)), f"Failed to match valid URL: {url}")

        for url in invalid_urls:
            self.assertFalse(bool(URL_REGEX.match(url)), f"Incorrectly matched invalid URL: {url}")
