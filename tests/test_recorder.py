import os
import time
import unittest

import numpy as np

from sentinel_cam.core.recorder import VideoRecorder, merge_audio_video
from sentinel_cam.utils.audio import AudioRecorder


class TestRecorders(unittest.TestCase):

    def setUp(self):
        self.video_path = "test_temp_video.mp4"
        self.audio_path = "test_temp_audio.wav"
        self.merged_path = "test_temp_merged.mp4"

    def tearDown(self):
        for path in (self.video_path, self.audio_path, self.merged_path):
            if os.path.exists(path):
                try:
                    os.remove(path)
                except Exception:
                    pass

    def test_video_recorder_write(self):
        frame_size = (640, 480)
        fps = 10
        recorder = VideoRecorder(self.video_path, frame_size, fps)
        recorder.start()

        # Write 5 dummy black frames
        dummy_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        for _ in range(5):
            recorder.put_frame(dummy_frame)
            time.sleep(0.05)

        recorder.stop()

        # Check if file was created and is not empty
        self.assertTrue(os.path.exists(self.video_path))
        self.assertGreater(os.path.getsize(self.video_path), 0)
        self.assertGreater(recorder.duration, 0.0)

    def test_audio_recorder_mock(self):
        # We can test AudioRecorder properties without actual microphone hardware by calling stop immediately
        # Since run() will exit early if pyaudio.PyAudio() fails or has no devices, it is safe
        recorder = AudioRecorder(path=self.audio_path)
        recorder.start()
        time.sleep(0.1)
        recorder.stop()

        # Whether the file was written depends on PyAudio/mic availability on the system.
        # But the thread should terminate cleanly without raising exceptions.
        self.assertFalse(recorder.is_alive())

    def test_merge_utility_no_files(self):
        # Merge should return False if files don't exist
        success = merge_audio_video(
            "non_existent_vid.mp4", "non_existent_aud.wav", self.merged_path
        )
        self.assertFalse(success)
