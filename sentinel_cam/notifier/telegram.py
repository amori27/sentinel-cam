import logging
import os
import re
import shutil
import subprocess
import threading
import time
from typing import Any, Callable, Dict, Optional

import requests

logger = logging.getLogger("sentinel_cam.telegram")

# Match RTSP, RTMP, HTTP direct video streams
URL_REGEX = re.compile(
    r"^(https?|rtsp|rtmp)://"
    r"(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|"
    r"localhost|\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"
    r"(?::\d+)?(?:/?|[/?]\S+)$",
    re.IGNORECASE,
)


class TelegramNotifier:
    """Handles sending Telegram messages and files, and running a polling update listener."""

    def __init__(self, token: str, chat_id: str):
        self.token = token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{self.token}"
        self.polling_thread: Optional[threading.Thread] = None
        self.running = False
        self.last_update_id: Optional[int] = None
        self.command_handler: Optional[Callable[[str], str]] = None

    def send_message(self, text: str, parse_mode: Optional[str] = None) -> bool:
        """Sends a text message to the designated Telegram chat."""
        url = f"{self.base_url}/sendMessage"
        payload = {"chat_id": self.chat_id, "text": text}
        if parse_mode:
            payload["parse_mode"] = parse_mode

        try:
            response = requests.post(url, json=payload, timeout=10.0)
            if response.status_code == 200:
                return True
            logger.error(f"Failed to send Telegram message: {response.text}")
            return False
        except Exception as e:
            logger.error(f"Exception sending Telegram message: {e}")
            return False

    def send_file(self, file_path: str, caption: Optional[str] = None) -> bool:
        """Sends a file (photo, video, gif, log) to the designated Telegram chat."""
        if not os.path.exists(file_path):
            logger.error(f"File not found to send: {file_path}")
            return False

        # Limit file size check (50MB is Telegram's bot document limit)
        size_mb = os.path.getsize(file_path) / (1024 * 1024)
        if size_mb > 49.0:
            self.send_message(
                f"File '{os.path.basename(file_path)}' is too large ({size_mb:.1f}MB) to send via Telegram."
            )
            return False

        url = f"{self.base_url}/sendDocument"
        payload = {"chat_id": self.chat_id}
        if caption:
            payload["caption"] = caption

        try:
            logger.info(f"Uploading file: {file_path} ({size_mb:.1f}MB)")
            with open(file_path, "rb") as f:
                files = {"document": f}
                response = requests.post(url, data=payload, files=files, timeout=120.0)

            if response.status_code == 200:
                logger.info(f"File sent successfully: {os.path.basename(file_path)}")
                return True
            logger.error(f"Failed to send Telegram file: {response.text}")
            return False
        except Exception as e:
            logger.error(f"Exception sending Telegram file: {e}")
            return False

    def send_file_threaded(self, file_path: str, caption: Optional[str] = None) -> None:
        """Asynchronously sends a file in a background thread."""
        threading.Thread(target=self.send_file, args=(file_path, caption), daemon=True).start()

    def start_polling(self, command_handler: Callable[[str], str]) -> None:
        """Starts the Telegram polling update loop in a background thread."""
        if self.running:
            logger.warning("Telegram polling listener is already running.")
            return

        self.command_handler = command_handler
        self.running = True
        self.polling_thread = threading.Thread(target=self._polling_loop, daemon=True)
        self.polling_thread.start()
        logger.info("Telegram notifier polling loop started.")

    def stop_polling(self) -> None:
        """Stops the polling update loop."""
        self.running = False
        if self.polling_thread:
            self.polling_thread.join(timeout=5.0)
        logger.info("Telegram notifier polling loop stopped.")

    def _polling_loop(self) -> None:
        url = f"{self.base_url}/getUpdates"
        while self.running:
            params: Dict[str, Any] = {"timeout": 15}
            if self.last_update_id is not None:
                params["offset"] = self.last_update_id + 1

            try:
                # Use long-polling timeout to avoid CPU spinning
                response = requests.get(url, params=params, timeout=20.0)
                if response.status_code != 200:
                    logger.error(
                        f"Telegram polling failed (HTTP {response.status_code}): {response.text}"
                    )
                    time.sleep(5.0)
                    continue

                data = response.json()
                results = data.get("result", [])
                for update in results:
                    self.last_update_id = update.get("update_id")
                    message = update.get("message", {})
                    chat_id = str(message.get("chat", {}).get("id", ""))

                    # Only respond to commands from the configured Chat ID (Security protection)
                    if chat_id == self.chat_id:
                        text = message.get("text", "")
                        if text:
                            self._handle_incoming_text(text)
            except requests.exceptions.RequestException:
                # Network glitch, sleep briefly and retry
                time.sleep(2.0)
            except Exception as e:
                logger.error(f"Error in Telegram polling loop: {e}")
                time.sleep(5.0)

    def _handle_incoming_text(self, text: str) -> None:
        text_clean = text.strip()
        # Direct RTSP/HTTP playback trigger
        if URL_REGEX.match(text_clean):
            self.send_message(
                "▶*Received stream URL. Launching playback...*", parse_mode="Markdown"
            )
            play_stream(text_clean, self.send_message)
            return

        if self.command_handler:
            try:
                response = self.command_handler(text_clean)
                if response:
                    self.send_message(response, parse_mode="Markdown")
            except Exception as e:
                logger.error(f"Error processing command '{text_clean}': {e}")
                self.send_message(f"Error processing command: {str(e)}")


def play_stream(url: str, send_message_func: Callable[[str], bool]) -> None:
    """Launches local video/audio player for RTSP or Web streams."""

    def _play():
        # Check system tools for stream playing
        ffplay_path = shutil.which("ffplay")
        vlc_path = shutil.which("vlc")

        if ffplay_path:
            cmd = [ffplay_path, "-nodisp", "-autoexit", "-window_title", "SentinelCam Stream", url]
        elif vlc_path:
            cmd = [vlc_path, "--no-video-title-show", "--play-and-exit", url]
        else:
            logger.error("Neither ffplay nor vlc is installed. Cannot play stream.")
            send_message_func(
                "Stream playback failed: Neither `ffplay` nor `vlc` was found in PATH."
            )
            return

        try:
            logger.info(f"Playing stream in background: {url}")
            result = subprocess.run(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=180.0
            )
            if result.returncode == 0:
                send_message_func("⏹Stream playback finished successfully.")
            else:
                logger.error(
                    f"Stream player finished with return code {result.returncode}: {result.stderr}"
                )
                send_message_func("⏹Stream playback stopped.")
        except subprocess.TimeoutExpired:
            logger.info("Stream playback session timed out (max 3 minutes).")
            send_message_func("⏹Stream playback session reached 3-minute limit.")
        except Exception as e:
            logger.error(f"Exception during stream play: {e}")
            send_message_func(f"Playback process crashed: {str(e)}")

    threading.Thread(target=_play, daemon=True).start()
