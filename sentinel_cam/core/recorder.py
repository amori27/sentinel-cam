import os
import time
import queue
import logging
import subprocess
import threading
import shutil
from typing import Tuple, Optional
import cv2
import numpy as np

logger = logging.getLogger("sentinel_cam.recorder")


class VideoRecorder(threading.Thread):
    """Thread for writing video frames asynchronously from a thread-safe Queue to an MP4 file."""

    def __init__(self, path: str, frame_size: Tuple[int, int], fps: int = 20):
        super().__init__(daemon=True)
        self.path = path
        self.frame_size = frame_size
        self.fps = fps
        self.running = True
        self.frame_queue: queue.Queue = queue.Queue(maxsize=fps * 10)  # Max 10 seconds of buffer
        self.writer = cv2.VideoWriter(
            path,
            cv2.VideoWriter_fourcc(*'mp4v'),
            self.fps,
            self.frame_size
        )
        self.start_time = 0.0
        self.duration = 0.0

        if not self.writer.isOpened():
            logger.error(f"Failed to open VideoWriter for path: {self.path}")

    def put_frame(self, frame: np.ndarray) -> None:
        """Puts a frame in the queue. Non-blocking; discards if queue is full."""
        try:
            self.frame_queue.put_nowait(frame.copy())
        except queue.Full:
            logger.warning("Video recorder queue full. Dropping frame.")
        except Exception as e:
            logger.error(f"Error putting frame in queue: {e}")

    def run(self) -> None:
        self.start_time = time.time()
        logger.info(f"Starting video recording: {self.path}")

        while self.running or not self.frame_queue.empty():
            try:
                frame = self.frame_queue.get(timeout=0.2)
                if self.writer.isOpened():
                    self.writer.write(frame)
                self.frame_queue.task_done()
            except queue.Empty:
                if not self.running:
                    break

        if self.writer.isOpened():
            self.writer.release()

        self.duration = time.time() - self.start_time
        logger.info(f"Video recording saved: {self.path} ({self.duration:.1f}s)")

    def stop(self) -> None:
        """Stops video recording loop, allowing queue to flush."""
        self.running = False
        self.join(timeout=5.0)
        if self.is_alive():
            logger.warning("Force releasing video writer due to thread join timeout.")
            if self.writer.isOpened():
                self.writer.release()


def merge_audio_video(video_path: str, audio_path: str, output_path: str) -> bool:
    """Uses FFmpeg subprocess to merge video and audio into a single MP4."""
    if not os.path.exists(video_path):
        logger.error(f"Cannot merge: video file not found at {video_path}")
        return False

    if not os.path.exists(audio_path):
        logger.warning(f"Audio file not found at {audio_path}. Renaming video directly to output.")
        try:
            shutil.move(video_path, output_path)
            return True
        except Exception as e:
            logger.error(f"Failed to rename video: {e}")
            return False

    if shutil.which("ffmpeg") is None:
        logger.error("FFmpeg not found in PATH. Skipping audio/video merge.")
        return False

    cmd = [
        "ffmpeg", "-y",
        "-i", video_path,
        "-i", audio_path,
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "128k",
        "-shortest",
        output_path
    ]

    try:
        logger.info(f"Merging audio/video: {video_path} + {audio_path} -> {output_path}")
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=30.0
        )
        if result.returncode == 0:
            logger.info("Audio/video merge successful.")
            return True
        else:
            logger.error(f"FFmpeg error: {result.stderr}")
            return False
    except subprocess.TimeoutExpired:
        logger.error("FFmpeg merge process timed out.")
        return False
    except Exception as e:
        logger.error(f"Exception during FFmpeg merge: {e}")
        return False
