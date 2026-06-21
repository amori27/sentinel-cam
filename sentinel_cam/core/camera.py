import time
import logging
import threading
from typing import Tuple, Union, Optional
import cv2
import numpy as np

logger = logging.getLogger("sentinel_cam.camera")


class CameraManager:
    """Wrapper for cv2.VideoCapture to handle camera state, thread-safe reads, and auto-recovery."""

    def __init__(self, source: Union[int, str] = 0, fallback_retry_sec: float = 2.0):
        self.source = source
        self.fallback_retry_sec = fallback_retry_sec
        self.cap: Optional[cv2.VideoCapture] = None
        self.lock = threading.Lock()
        self.frame_width = 640
        self.frame_height = 480
        self.frame_size = (self.frame_width, self.frame_height)
        
        self.initialize_camera()

    def initialize_camera(self) -> bool:
        """Attempts to open the camera source."""
        with self.lock:
            if self.cap is not None:
                self.cap.release()
                
            logger.info(f"Initializing camera source: {self.source}")
            self.cap = cv2.VideoCapture(self.source)
            if not self.cap.isOpened():
                logger.error(f"Failed to open camera source: {self.source}")
                return False
                
            # Optimize camera parameters
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimize latency buffer
            
            self.frame_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            self.frame_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            self.frame_size = (self.frame_width, self.frame_height)
            logger.info(f"Camera opened successfully: {self.frame_width}x{self.frame_height}")
            return True

    def read_frame(self) -> Tuple[bool, Optional[np.ndarray]]:
        """Reads a single frame from the camera. Thread-safe and handles recovery on failure."""
        with self.lock:
            if self.cap is None or not self.cap.isOpened():
                logger.warning("Camera is not opened. Attempting reconnection...")
                # Release and retry
                if self.cap is not None:
                    self.cap.release()
                self.cap = cv2.VideoCapture(self.source)
                if not self.cap.isOpened():
                    return False, None

            try:
                ret, frame = self.cap.read()
                if not ret or frame is None:
                    logger.warning("Failed to grab frame from camera. Triggering reconnection...")
                    self.cap.release()
                    time.sleep(self.fallback_retry_sec)
                    self.cap = cv2.VideoCapture(self.source)
                    return False, None
                return True, frame.copy()
            except Exception as e:
                logger.error(f"Exception during frame read: {e}")
                return False, None

    def is_active(self) -> bool:
        """Returns True if the camera source is open and active."""
        with self.lock:
            return self.cap is not None and self.cap.isOpened()

    def release(self) -> None:
        """Releases the camera resources."""
        with self.lock:
            if self.cap is not None:
                self.cap.release()
                self.cap = None
            logger.info("Camera resources released successfully.")
