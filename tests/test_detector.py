import unittest
import numpy as np
from sentinel_cam.core.detector import MotionDetector


class TestMotionDetector(unittest.TestCase):

    def setUp(self):
        self.frame_size = (640, 480)
        self.detector = MotionDetector(
            algorithm="KNN",
            motion_threshold=100,  # low threshold for test
            frame_size=self.frame_size
        )

    def test_detector_no_motion(self):
        # Generate 5 identical black frames to train background model
        for _ in range(5):
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            motion_detected, thresh, boxes = self.detector.process_frame(frame)
            
        # The 6th frame with no change should report no motion
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        motion_detected, thresh, boxes = self.detector.process_frame(frame)
        
        self.assertFalse(motion_detected)
        self.assertEqual(len(boxes), 0)

    def test_detector_motion_detection(self):
        # Train background model with black frames
        for _ in range(5):
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            self.detector.process_frame(frame)

        # Introduce a large white square (motion) in the center of the frame
        motion_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        motion_frame[200:300, 200:300, :] = 255

        motion_detected, thresh, boxes = self.detector.process_frame(motion_frame)

        self.assertTrue(motion_detected)
        self.assertGreater(len(boxes), 0)

        # Check if coordinates make sense
        x, y, w, h = boxes[0]
        self.assertTrue(0 <= x <= 640)
        self.assertTrue(0 <= y <= 480)
        self.assertTrue(w > 0)
        self.assertTrue(h > 0)

    def test_heatmap_operations(self):
        # Reset
        self.detector.reset_heatmap()
        self.assertEqual(np.sum(self.detector.heatmap), 0.0)

        # Create dummy threshold mask with motion
        thresh = np.zeros((480, 640), dtype=np.uint8)
        thresh[100:150, 100:150] = 255

        self.detector.update_heatmap(thresh)
        self.assertGreater(np.sum(self.detector.heatmap), 0.0)

        # Heatmap image generation
        heatmap_img = self.detector.generate_heatmap_image()
        self.assertEqual(heatmap_img.shape, (480, 640, 3))

        # Heatmap blending
        bg = np.ones((480, 640, 3), dtype=np.uint8) * 100
        blended_img = self.detector.generate_heatmap_image(background_frame=bg)
        self.assertEqual(blended_img.shape, (480, 640, 3))

        # Reset verification
        self.detector.reset_heatmap()
        self.assertEqual(np.sum(self.detector.heatmap), 0.0)

    def test_draw_annotations(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        boxes = [(10, 20, 50, 60)]
        annotated = self.detector.draw_annotations(frame, boxes)
        
        # Bounding box should have drawn something on the frame (not pure black anymore)
        self.assertGreater(np.sum(annotated), 0.0)
        self.assertEqual(annotated.shape, (480, 640, 3))
unitTest = True
