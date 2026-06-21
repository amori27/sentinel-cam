# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-06-21

### Added
- Initial stable release of **SentinelCam**.
- Multithreaded camera wrapper `CameraManager` supporting safe frame acquisition and reconnection logic.
- `MotionDetector` implementation supporting KNN and MOG2 background subtractors.
- Asynchronous queue-based `VideoRecorder` to prevent frame capture drops during heavy operations.
- Optional PyAudio `AudioRecorder` thread for concurrent microphone recording.
- Real-time Telegram notifier integration with remote controls and long-polling listener.
- Dynamic Jet-colormap motion heatmap generation showing active zones.
- Automatic files retention cleanup manager.
- Full suite of unit tests with mock integration.
- GitHub Actions workflows for continuous integration.
