import os
import sys
import time
import signal
import logging
import datetime
import threading
import shutil
from typing import List, Optional, Tuple

import cv2
import numpy as np

# Package imports
from sentinel_cam.config import Config
from sentinel_cam.core.camera import CameraManager
from sentinel_cam.core.detector import MotionDetector
from sentinel_cam.core.recorder import VideoRecorder, merge_audio_video
from sentinel_cam.notifier.telegram import TelegramNotifier
from sentinel_cam.utils.audio import AudioRecorder, PYAUDIO_AVAILABLE
from sentinel_cam.utils.media import save_photo, save_gif
from sentinel_cam.utils.helpers import make_storage_paths, cleanup_old_directories, ensure_dir

logger = logging.getLogger("sentinel_cam.main")


class SurveillanceManager:
    """Main orchestrator for camera reads, motion detection, recording, and telegram messaging."""

    def __init__(self, config_path: Optional[str] = None):
        self.config = Config(config_path)
        if not self.config.validate():
            sys.exit(1)

        # Set up logging to file and stdout
        self._setup_logging()

        logger.info("Initializing SentinelCam components...")

        # Initialize hardware/detectors
        self.camera = CameraManager(self.config.CAMERA_SOURCE)
        self.detector = MotionDetector(
            algorithm=self.config.DETECTION_ALGORITHM,
            motion_threshold=self.config.MOTION_THRESHOLD,
            frame_size=self.camera.frame_size
        )

        # Initialize Notifier
        self.notifier = TelegramNotifier(
            token=self.config.TELEGRAM_TOKEN,
            chat_id=self.config.TELEGRAM_CHAT_ID
        )

        # State Variables
        self.running = False
        self.is_recording = False
        self.motion_count = 0
        self.last_motion_time: Optional[datetime.datetime] = None
        self.motion_start_time: Optional[datetime.datetime] = None

        # Recording instances
        self.video_recorder: Optional[VideoRecorder] = None
        self.audio_recorder: Optional[AudioRecorder] = None
        self.auto_video_path = ""
        self.auto_audio_path = ""

        # Thread management
        self.motion_thread: Optional[threading.Thread] = None
        self.lock = threading.Lock()

        # Check dependencies
        self._check_system_dependencies()

    def _setup_logging(self) -> None:
        """Sets up root logging to both console and log file."""
        root = logging.getLogger()
        root.setLevel(logging.INFO)

        # Formatter
        formatter = logging.Formatter('[%(asctime)s] %(levelname)s [%(name)s]: %(message)s')

        # Console handler
        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(formatter)
        root.addHandler(console)

        # File handler
        try:
            file_handler = logging.FileHandler(self.config.LOG_FILE)
            file_handler.setFormatter(formatter)
            root.addHandler(file_handler)
            logger.info(f"Log file initialized: {self.config.LOG_FILE}")
        except Exception as e:
            logger.error(f"Failed to initialize log file {self.config.LOG_FILE}: {e}")

    def _check_system_dependencies(self) -> None:
        """Logs warnings or errors based on missing system utilities."""
        if shutil.which("ffmpeg") is None:
            logger.warning("FFmpeg is not installed or not in PATH. Audio/video merging and GIF creation might fail.")
        if shutil.which("ffplay") is None and shutil.which("vlc") is None:
            logger.warning("Neither FFplay nor VLC found in PATH. RTSP stream playing feature will not be available locally.")

    def handle_command(self, cmd: str) -> str:
        """Command handler dispatcher for Telegram messages."""
        cmd = cmd.strip()
        cmd_lower = cmd.lower()

        if cmd_lower in ("/start", "/help"):
            return (
                "🛡️ *SentinelCam Surveillance Bot v1.0*\n\n"
                "Available Commands:\n"
                "• `/status` - Current status information\n"
                "• `/photo` - Capture immediate snapshot\n"
                "• `/live` - Generate and send a 5-second live GIF\n"
                "• `/cleanup` - Purge recordings older than retention limit\n"
                "• `/say <text>` - Local text-to-speech warning\n\n"
                "*Direct Stream:* Send any video link (RTSP/HTTP) to launch player locally."
            )

        elif cmd_lower == "/status":
            with self.lock:
                status_text = (
                    "📊 *SentinelCam Status Report*\n"
                    f"• Monitoring Status: `{'ACTIVE' if self.running else 'STOPPED'}`\n"
                    f"• Auto-Recording: `{'RECORDING' if self.is_recording else 'STANDBY'}`\n"
                    f"• Alerts Triggered today: `{self.motion_count}`\n"
                    f"• Video Module: `{'ENABLED' if self.config.ENABLE_VIDEO else 'DISABLED'}`\n"
                    f"• Audio Module: `{'ENABLED' if self.config.ENABLE_AUDIO else 'DISABLED'}`\n"
                    f"• Retention Settings: `{self.config.FILE_RETENTION_DAYS} Days`"
                )
                return status_text

        elif cmd_lower == "/photo":
            success, frame = self.camera.read_frame()
            if not success or frame is None:
                return "❌ Error: Could not grab frame from camera."
            
            # Save photo to temporary location and send
            ts = datetime.datetime.now().strftime("%H%M%S")
            photo_dir = os.path.join(self.config.RECORDINGS_DIR, "snapshots")
            ensure_dir(photo_dir)
            photo_path = os.path.join(photo_dir, f"manual_{ts}.jpg")
            
            if save_photo(frame, photo_path, self.config.PHOTO_QUALITY):
                self.notifier.send_file_threaded(photo_path, caption="📸 Snapshot taken manually")
                return "📸 Capturing snapshot..."
            return "❌ Failed to save snapshot."

        elif cmd_lower == "/live":
            # Generate GIF in a background thread to prevent blocking Telegram bot polling
            threading.Thread(target=self._generate_manual_gif, daemon=True).start()
            return "🎞️ Recording 5-second live GIF..."

        elif cmd_lower == "/cleanup":
            deleted = cleanup_old_directories(self.config.RECORDINGS_DIR, self.config.FILE_RETENTION_DAYS)
            return f"🧹 Cleanup finished. Deleted `{deleted}` old directory profiles."

        elif cmd_lower.startswith("/say "):
            text = cmd[5:].strip()
            if not text:
                return "❌ Usage: `/say <message>`"
            threading.Thread(target=self._speak_text, args=(text,), daemon=True).start()
            return f"🗣️ Broadcasting warning text: \"{text}\""

        else:
            return "❓ Unknown command. Send `/help` for options."

    def _generate_manual_gif(self) -> None:
        """Records frames and sends a GIF in background."""
        logger.info("Starting manual GIF capture...")
        frames = []
        fps = self.config.VIDEO_FPS
        total_frames = int(self.config.GIF_DURATION_SECONDS * fps)
        interval = 1.0 / fps

        for _ in range(total_frames):
            success, frame = self.camera.read_frame()
            if success and frame is not None:
                frames.append(frame)
            time.sleep(interval)

        if not frames:
            self.notifier.send_message("❌ Failed to capture any frames for GIF.")
            return

        ts = datetime.datetime.now().strftime("%H%M%S")
        gif_dir = os.path.join(self.config.RECORDINGS_DIR, "gifs")
        ensure_dir(gif_dir)
        gif_path = os.path.join(gif_dir, f"live_{ts}.gif")

        if save_gif(frames, gif_path, fps):
            self.notifier.send_file(gif_path, caption="🎞️ 5s Live Loop")
        else:
            self.notifier.send_message("❌ Failed to render GIF.")

    def _speak_text(self, text: str) -> None:
        """Renders TTS and plays it locally via pydub."""
        try:
            from gtts import gTTS
            from pydub import AudioSegment
            from pydub.playback import play

            tts = gTTS(text=text, lang="ar")
            temp_file = "temp_speech.mp3"
            tts.save(temp_file)
            
            # Play using pydub
            audio = AudioSegment.from_mp3(temp_file)
            play(audio)
            
            # Cleanup
            if os.path.exists(temp_file):
                os.remove(temp_file)
            logger.info(f"Local voice broadcast completed for text: {text}")
        except Exception as e:
            logger.error(f"Text-to-speech playing crashed: {e}")
            self.notifier.send_message(f"❌ Audio broadcast crashed: {str(e)}")

    def start(self) -> None:
        """Starts monitoring and notifier loops."""
        with self.lock:
            if self.running:
                logger.warning("SentinelCam is already running.")
                return
            self.running = True

        logger.info("Starting SentinelCam bot service...")
        self.notifier.send_message("🛡️ *SentinelCam Surveillance bot started and active.*", parse_mode="Markdown")

        # Start Telegram Polling
        self.notifier.start_polling(self.handle_command)

        # Start Motion Detection loop
        self.motion_thread = threading.Thread(target=self._motion_loop, daemon=True)
        self.motion_thread.start()

    def stop(self) -> None:
        """Stops loops and releases camera/notifier resources."""
        with self.lock:
            if not self.running:
                return
            self.running = False

        logger.info("Stopping SentinelCam bot service...")
        self.notifier.send_message("🛑 *SentinelCam bot shutting down. Surveillance deactivated.*", parse_mode="Markdown")

        # Stop polling
        self.notifier.stop_polling()

        # Stop recordings if running
        self._stop_current_recordings()

        # Release Camera
        self.camera.release()

        if self.motion_thread:
            self.motion_thread.join(timeout=5.0)

        logger.info("SentinelCam deactivated.")

    def _stop_current_recordings(self) -> None:
        """Stops any currently active auto-recordings."""
        if self.video_recorder:
            self.video_recorder.stop()
            self.video_recorder = None
        if self.audio_recorder:
            self.audio_recorder.stop()
            self.audio_recorder = None
        self.is_recording = False

    def _motion_loop(self) -> None:
        """Main detection loop that captures frames, runs background subtraction, and starts recording."""
        logger.info("Automatic motion monitoring loop started.")
        fps_interval = 1.0 / self.config.VIDEO_FPS

        while self.running:
            loop_start = time.time()
            success, frame = self.camera.read_frame()
            if not success or frame is None:
                time.sleep(0.1)
                continue

            # Process frame for motion
            motion_detected, thresh, bounding_boxes = self.detector.process_frame(frame)
            now = datetime.datetime.now()

            # Render annotations if privacy indicator is on, otherwise draw on output video only
            display_frame = frame.copy()
            if self.config.PRIVACY_INDICATOR:
                cv2.circle(display_frame, (30, 30), 8, (0, 0, 255), -1)  # Red recording dot
                
            # Draw red alerting bounding boxes on the recorded feed
            annotated_frame = self.detector.draw_annotations(display_frame, bounding_boxes)
            
            # Put timestamp on frame
            timestamp_str = now.strftime("%Y-%m-%d %H:%M:%S")
            cv2.putText(
                annotated_frame,
                timestamp_str,
                (10, self.camera.frame_height - 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )

            # Determine motion alert transition
            if motion_detected:
                if self.motion_start_time is None:
                    self.motion_start_time = now
                elif (now - self.motion_start_time).total_seconds() >= self.config.ALERT_DELAY_SECONDS:
                    # Alert trigger threshold met
                    if not self.is_recording:
                        self._start_motion_recording(annotated_frame, now)
                    
                    # Update movement heatmap
                    self.detector.update_heatmap(thresh)
                
                self.last_motion_time = now
            else:
                self.motion_start_time = None

            # Check if active recording should be terminated
            if self.is_recording:
                # Pipe frame to recorder queue
                if self.video_recorder:
                    self.video_recorder.put_frame(annotated_frame)

                if self.last_motion_time and (now - self.last_motion_time).total_seconds() > self.config.OFF_DELAY_SECONDS:
                    self._stop_motion_recording()

            # Adjust FPS timing delay dynamically
            elapsed = time.time() - loop_start
            delay = max(0.001, fps_interval - elapsed)
            time.sleep(delay)

    def _start_motion_recording(self, trigger_frame: np.ndarray, timestamp: datetime.datetime) -> None:
        """Starts video/audio recorders and sends alert notification."""
        with self.lock:
            self.is_recording = True
            self.motion_count += 1

        logger.info(f"Motion alert triggered #{self.motion_count}")

        # Send Text alert
        date_str = timestamp.strftime("%Y-%m-%d %H:%M:%S")
        self.notifier.send_message(
            f"🚨 *SECURITY ALERT #{self.motion_count}*\n"
            f"• Motion detected at: `{date_str}`\n"
            "• Video & Audio capture started.",
            parse_mode="Markdown"
        )

        # Generate paths
        folder, self.auto_video_path, self.auto_audio_path = make_storage_paths(
            self.config.RECORDINGS_DIR, prefix="auto"
        )

        # Save and send immediate photo snapshot
        photo_path = os.path.join(folder, f"trigger_{timestamp.strftime('%H%M%S')}.jpg")
        if save_photo(trigger_frame, photo_path, self.config.PHOTO_QUALITY):
            self.notifier.send_file_threaded(photo_path, caption="📸 Alert trigger snapshot")

        # Start Video Recorder
        if self.config.ENABLE_VIDEO:
            self.video_recorder = VideoRecorder(
                self.auto_video_path,
                self.camera.frame_size,
                self.config.VIDEO_FPS
            )
            self.video_recorder.start()

        # Start Audio Recorder
        if self.config.ENABLE_AUDIO:
            self.audio_recorder = AudioRecorder(
                self.auto_audio_path,
                rate=self.config.RATE,
                channels=self.config.CHANNELS,
                chunk=self.config.CHUNK
            )
            self.audio_recorder.start()

    def _stop_motion_recording(self) -> None:
        """Stops recorders, runs merger post-processing, sends files, and resets heatmap."""
        logger.info("Motion activity ended. Finalizing recording process...")
        
        # Save values and reset states
        video_rec = self.video_recorder
        audio_rec = self.audio_recorder
        video_path = self.auto_video_path
        audio_path = self.auto_audio_path

        self.video_recorder = None
        self.audio_recorder = None
        self.is_recording = False

        # Stop threads asynchronously to avoid blocking main thread
        def post_process_job():
            video_dur = 0.0
            audio_dur = 0.0

            if video_rec:
                video_rec.stop()
                video_dur = video_rec.duration
            if audio_rec:
                audio_rec.stop()
                audio_dur = audio_rec.duration

            # Notify user
            self.notifier.send_message(
                f"✅ *Motion alert finalized.*\n"
                f"• Video Duration: `{video_dur:.1f}s`\n"
                f"• Audio Duration: `{audio_dur:.1f}s`"
            )

            # Merge audio & video
            merged_path = video_path.replace(".mp4", "_merged.mp4")
            merge_success = merge_audio_video(video_path, audio_path, merged_path)

            # Send files
            if merge_success and os.path.exists(merged_path):
                self.notifier.send_file(merged_path, caption="🎬 Security Event Video")
                # Remove unmerged video
                if os.path.exists(video_path):
                    os.remove(video_path)
            else:
                if os.path.exists(video_path):
                    self.notifier.send_file(video_path, caption="🎬 Security Event Video (Silent)")

            # Send Audio separately if requested or fallback
            if self.config.ENABLE_AUDIO and os.path.exists(audio_path):
                self.notifier.send_file(audio_path, caption="🎙️ Security Event Audio (HQ WAV)")
                os.remove(audio_path)

            # Generate and send activity heatmap image
            # Try to grab a background snapshot frame
            success, bg_frame = self.camera.read_frame()
            heatmap_img = self.detector.generate_heatmap_image(
                background_frame=bg_frame if success else None,
                alpha=0.6
            )
            heatmap_path = video_path.replace(".mp4", "_heatmap.jpg")
            if save_photo(heatmap_img, heatmap_path, self.config.PHOTO_QUALITY):
                self.notifier.send_file(heatmap_path, caption="🔥 Security Alert Activity Heatmap")
                os.remove(heatmap_path)

            # Reset activity heatmap
            self.detector.reset_heatmap()

        threading.Thread(target=post_process_job, daemon=True).start()


def main():
    manager = SurveillanceManager()
    
    # Graceful shutdown signals
    def signal_handler(sig, frame):
        logger.info("Intercepted exit signal. Shutting down...")
        manager.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    manager.start()

    # Keep main thread alive
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        pass
    finally:
        manager.stop()


if __name__ == "__main__":
    main()
