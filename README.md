# SentinelCam 🛡️

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](setup.py)
[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)](#)
[![Security Policy](https://img.shields.io/badge/security-policy-success.svg)](SECURITY.md)

SentinelCam is a production-grade, lightweight, and local-first motion surveillance system integrated directly with a Telegram notification bot. Written in modern Python, it runs background subtraction analysis on live webcam feeds, records video asynchronously to prevent frame drops, and delivers real-time alerts, snaps, clips, and activity heatmaps directly to your chat.

---

## Key Features ⚡

- **Advanced Motion Detection**: Configurable KNN or MOG2 background subtractor algorithms with morphology filtering to minimize noise and shadows.
- **Asynchronous Queue Recorder**: Prevents frame capture drops during high CPU spikes by writing video frames in a separate worker thread.
- **Concurrent HQ Audio**: Optional concurrent microphone capturing using PyAudio, merged directly into final MP4 clips via FFmpeg.
- **Activity Heatmap Engine**: Generates and sends a JET-colormap activity overlay at the end of each motion sequence to visualize motion paths.
- **Live looping GIF Snaps**: Request a 5-second live loop snapshot via Telegram command `/live`.
- **RTSP & Web Stream Player**: Cast HTTP/RTSP feeds to a local player (VLC/FFplay) using direct Telegram link messages.
- **Automatic Archives Retention**: Periodically sweeps the recording directory to purge recordings exceeding retention configurations.
- **Security-First Architecture**: Strictly verifies chat sources, uses shell injection safeguards, and validates incoming playback URLs.

---

## System Architecture 🏗️

```mermaid
graph TD
    A[Camera Manager] -->|Raw Frames| B[Motion Detector]
    B -->|Motion Events| C[Surveillance Manager]
    C -->|Alert & Frame Queue| D[Video & Audio Recorders]
    C -->|Photo / GIF / Alerts| E[Telegram Notifier]
    E -->|Commands| C
    D -->|Post-processing: FFmpeg| F[Media Processor]
    F -->|Merged MP4 / Wav| E
```

---

## Installation ⚙️

### 1. System Requirements

Ensure you have **FFmpeg** installed (required for media merging and loop generation):

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install ffmpeg portaudio19-dev

# macOS (Homebrew)
brew install ffmpeg portaudio
```

### 2. Package Installation

Clone the repository and install the dependencies in editable mode:

```bash
git clone https://github.com/yourusername/sentinel-cam.git
cd sentinel-cam
pip install -e .
```

To install development dependencies (testing, formatting, linting):

```bash
pip install -e .[dev]
```

---

## Configuration 🔧

Copy the configuration template and populate it with your Telegram bot token and personal chat ID:

```bash
cp .env.example .env
```

Open `.env` and set the variables:

```env
TELEGRAM_TOKEN=123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ
TELEGRAM_CHAT_ID=987654321

# Detection settings
MOTION_THRESHOLD=2500
DETECTION_ALGORITHM=KNN

# Storage
FILE_RETENTION_DAYS=7
```

---

## Usage 🚀

### Running the Surveillance Bot

Run the bot directly using the command-line entrypoint:

```bash
sentinel-cam
```

Or execute as a Python module:

```bash
python -m sentinel_cam.main
```

### Telegram Remote Commands

SentinelCam will listen to commands sent in your authorized Telegram chat:
* `/status` - Displays surveillance statistics, active counts, and current options.
* `/photo` - Instructs the camera to capture a manual snap and send it to you.
* `/live` - Records and sends a 5-second live GIF animation.
* `/say <text>` - Casts local voice broadcasts using Text-to-Speech (gTTS).
* `/cleanup` - Purges old media recordings directories immediately.
* **Direct Stream URLs**: Send any direct RTSP or HTTP video stream link (e.g. `rtsp://camera-ip/feed`) to play it back locally on your surveillance server.

---

## API Reference 📚

SentinelCam is structured as a modular library.

### `sentinel_cam.core.camera.CameraManager`
Handles the webcam capture threads, resolution controls, and connection failures.
```python
from sentinel_cam.core.camera import CameraManager
camera = CameraManager(source=0)
success, frame = camera.read_frame()
```

### `sentinel_cam.core.detector.MotionDetector`
Executes background subtraction and returns bounding boxes.
```python
from sentinel_cam.core.detector import MotionDetector
detector = MotionDetector(algorithm="KNN", motion_threshold=2500)
motion_detected, mask, boxes = detector.process_frame(frame)
```

---

## Troubleshooting 🔍

- **PyAudio install fails**: Ensure the system package `portaudio19-dev` (or `portaudio` on macOS) is installed before running `pip install`. SentinelCam will automatically run in video-only mode if PyAudio is missing.
- **Webcam fails to open**: Check if another application is using the camera index (typically `0`). You can override the camera source inside `.env` by setting `CAMERA_SOURCE=1` (or specifying an RTSP URL).
- **Merge fails**: Ensure `ffmpeg` is available in your shell system PATH.

---

## Roadmap 🗺️

- [ ] Support object detection (YOLOv8 integration) for human/pet classification.
- [ ] Implement multi-camera support.
- [ ] Add an optional web-based live dashboards dashboard.
- [ ] Add support for hardware-accelerated video encodings (H.264/NVENC).

---

## Contributing 🤝

Contributions are welcome! Please read our [Contributing Guidelines](CONTRIBUTING.md) and [Code of Conduct](CODE_OF_CONDUCT.md) before submitting pull requests.

---

## License 📄

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
