# Security Policy

## Supported Versions

We actively support and patch the following versions of SentinelCam:

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |
| < 1.0.0 | :x:                |

## Reporting a Vulnerability

We take the security of SentinelCam seriously. If you find any security vulnerabilities or exposures, please do not open a public issue. Instead, follow these steps:

1. Send an email to **security@sentinelcam.io** with details of the vulnerability.
2. Include a description of the issue, steps to reproduce, and any potential exploits or proof of concepts.
3. We will acknowledge receipt of your report within 48 hours and work with you to coordinate a patch and release timeline.

## Guardrails Built into SentinelCam

To prevent common vulnerabilities in surveillance systems, SentinelCam implements the following controls:
- **Telegram Chat ID Verification**: The bot ignores all requests coming from unauthorized Chat IDs, preventing command injection and unauthorized feed viewing.
- **RTSP URL Validation**: Dynamic RTSP stream URL playback uses strict regex verification prior to execution.
- **Secure Subprocess Invocation**: Subprocess calls (e.g., FFmpeg) are executed as arrays without `shell=True` to eliminate shell command injection risks.
- **Path Traversal Shield**: Recording structures are restricted to predefined local date-structured directories.
