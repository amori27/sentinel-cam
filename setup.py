from setuptools import setup, find_packages

setup(
    name="sentinel_cam",
    version="1.0.0",
    description="SentinelCam: Lightweight, production-grade motion surveillance system with Telegram notification bot",
    author="SentinelCam Maintainers",
    url="https://github.com/user/sentinel-cam",
    packages=find_packages(),
    install_requires=[
        "opencv-python>=4.5.0",
        "numpy>=1.19.0",
        "requests>=2.25.0",
        "python-dotenv>=0.19.0",
        "pydub>=0.25.1",
        "imageio>=2.9.0",
        "imageio-ffmpeg>=0.4.5",
        "gTTS>=2.2.3",
    ],
    extras_require={
        "audio": ["pyaudio>=0.2.11"],
        "dev": [
            "pytest>=6.0",
            "pytest-cov>=2.0",
            "black>=22.0",
            "ruff>=0.0.100",
            "bandit>=1.7.0",
            "safety>=1.10.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "sentinel-cam=sentinel_cam.main:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: POSIX :: Linux",
    ],
    python_requires=">=3.8",
)
