import logging
from typing import List, Tuple

import cv2
import numpy as np

logger = logging.getLogger("sentinel_cam.detector")


class MotionDetector:
    """Handles background subtraction, motion contour detection, bounding boxes, and activity heatmaps."""

    def __init__(
        self,
        algorithm: str = "KNN",
        motion_threshold: int = 2500,
        frame_size: Tuple[int, int] = (640, 480),
        heatmap_decay: float = 0.95,
    ):
        self.algorithm = algorithm.upper()
        self.motion_threshold = motion_threshold
        self.frame_width, self.frame_height = frame_size
        self.heatmap_decay = heatmap_decay

        # Initialize background subtractor
        if self.algorithm == "MOG2":
            self.back_sub = cv2.createBackgroundSubtractorMOG2(
                history=500, varThreshold=16, detectShadows=True
            )
        else:
            self.back_sub = cv2.createBackgroundSubtractorKNN(
                dist2Threshold=1000, detectShadows=True
            )

        # Initialize heatmap
        self.heatmap = np.zeros((self.frame_height, self.frame_width), dtype=np.float32)

    def process_frame(
        self, frame: np.ndarray
    ) -> Tuple[bool, np.ndarray, List[Tuple[int, int, int, int]]]:
        """
        Processes a single frame for motion detection.
        Returns:
            - motion_detected (bool)
            - thresh (np.ndarray): Binary threshold mask of motion
            - bounding_boxes (list of Tuple[x, y, w, h]): Contours matching threshold
        """
        # Apply background subtractor
        fg_mask = self.back_sub.apply(frame)

        # KNN/MOG2 outputs: 0 for background, 127 for shadow, 255 for foreground.
        # We only care about foreground motion, so we threshold at 200.
        _, thresh = cv2.threshold(fg_mask, 200, 255, cv2.THRESH_BINARY)

        # Apply morphology to clean up noise (dilation/morph open)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
        thresh = cv2.dilate(thresh, kernel, iterations=2)

        # Find contours
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        motion_detected = False
        bounding_boxes = []

        for contour in contours:
            area = cv2.contourArea(contour)
            if area > self.motion_threshold:
                motion_detected = True
                x, y, w, h = cv2.boundingRect(contour)
                bounding_boxes.append((x, y, w, h))

        return motion_detected, thresh, bounding_boxes

    def update_heatmap(self, thresh_mask: np.ndarray) -> None:
        """Updates the motion heatmap using a decay factor and the threshold mask."""
        # Multiply current heatmap by decay factor
        self.heatmap = cv2.multiply(self.heatmap, self.heatmap_decay)
        # Add the binary threshold map (cast to float)
        self.heatmap = cv2.add(self.heatmap, thresh_mask.astype(np.float32))

    def generate_heatmap_image(
        self, background_frame: np.ndarray = None, alpha: float = 0.5
    ) -> np.ndarray:
        """
        Generates a colored JET-colormap image representing the motion heatmap.
        Optionally blends the heatmap image with a background frame.
        """
        # Normalize heatmap to 0-255
        norm = cv2.normalize(self.heatmap, None, 0, 255, cv2.NORM_MINMAX)
        heatmap_color = cv2.applyColorMap(norm.astype(np.uint8), cv2.COLORMAP_JET)

        if background_frame is not None:
            # Resize background_frame if it doesn't match heatmap size
            if background_frame.shape[:2] != (self.frame_height, self.frame_width):
                background_frame = cv2.resize(
                    background_frame, (self.frame_width, self.frame_height)
                )
            # Blend
            blended = cv2.addWeighted(heatmap_color, alpha, background_frame, 1 - alpha, 0)
            return blended

        return heatmap_color

    def draw_annotations(
        self,
        frame: np.ndarray,
        bounding_boxes: List[Tuple[int, int, int, int]],
        box_color: Tuple[int, int, int] = (0, 0, 255),
        thickness: int = 2,
    ) -> np.ndarray:
        """Draws bounding boxes and labels on a copy of the frame."""
        annotated_frame = frame.copy()
        for x, y, w, h in bounding_boxes:
            cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), box_color, thickness)
            cv2.putText(
                annotated_frame,
                "MOTION ALERT",
                (x, y - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                box_color,
                2,
            )
        return annotated_frame

    def reset_heatmap(self) -> None:
        """Resets the motion activity heatmap to zero."""
        self.heatmap = np.zeros((self.frame_height, self.frame_width), dtype=np.float32)
        logger.info("Heatmap reset.")
