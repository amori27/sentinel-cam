import logging
from typing import List
import cv2
import numpy as np
import imageio

logger = logging.getLogger("sentinel_cam.media")


def save_photo(frame: np.ndarray, path: str, quality: int = 90) -> bool:
    """Saves a frame as a JPEG image with the specified quality."""
    try:
        params = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        success = cv2.imwrite(path, frame, params)
        if success:
            logger.info(f"Photo saved successfully to {path}")
            return True
        else:
            logger.error(f"Failed to save photo to {path}")
            return False
    except Exception as e:
        logger.error(f"Exception while saving photo to {path}: {e}")
        return False


def save_gif(frames: List[np.ndarray], path: str, fps: int = 20) -> bool:
    """Saves a list of BGR frames as a GIF file using imageio."""
    if not frames:
        logger.warning("No frames provided to create GIF.")
        return False
    try:
        # Convert BGR (OpenCV) to RGB (ImageIO)
        rgb_frames = [cv2.cvtColor(f, cv2.COLOR_BGR2RGB) for f in frames]
        duration = 1.0 / fps
        imageio.mimsave(path, rgb_frames, duration=duration)
        logger.info(f"GIF saved successfully to {path} ({len(frames)} frames)")
        return True
    except Exception as e:
        logger.error(f"Exception while saving GIF to {path}: {e}")
        return False


def add_video_overlay(input_path: str, output_path: str, speed_factor: float = 1.0,
                      status_text: str = "Active") -> bool:
    """Reads a video, draws overlay text (speed, timestamp) on each frame, and writes to a new video."""
    try:
        cap = cv2.VideoCapture(input_path)
        if not cap.isOpened():
            logger.error(f"Failed to open video for overlay: {input_path}")
            return False

        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')

        writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        if not writer.isOpened():
            logger.error(f"Failed to open VideoWriter for overlay: {output_path}")
            cap.release()
            return False

        frame_count = 0
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                break

            # Add overlays
            cv2.putText(
                frame,
                f"Speed: x{speed_factor:.1f}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2
            )
            cv2.putText(
                frame,
                f"Time: {frame_count/fps:.1f}s",
                (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2
            )
            cv2.putText(
                frame,
                f"Status: {status_text}",
                (width - 150, height - 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

            writer.write(frame)
            frame_count += 1

        cap.release()
        writer.release()
        logger.info(f"Video overlays added successfully: {output_path}")
        return True
    except Exception as e:
        logger.error(f"Exception during video overlay addition: {e}")
        return False
