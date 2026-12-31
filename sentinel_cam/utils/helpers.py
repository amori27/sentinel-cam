import datetime
import logging
import os
import shutil
from typing import Tuple

logger = logging.getLogger("sentinel_cam.helpers")


def ensure_dir(path: str) -> None:
    """Ensures that a directory exists, creating it if necessary."""
    try:
        os.makedirs(path, exist_ok=True)
    except Exception as e:
        logger.error(f"Failed to create directory {path}: {e}")


def make_storage_paths(base_dir: str, prefix: str = "sec") -> Tuple[str, str, str]:
    """
    Generates structured paths for saving media.
    Structure: base_dir/YYYY-MM-DD/prefix_{v/a/photo}_timestamp.{mp4/wav/jpg}
    Returns:
        - folderpath
        - videopath
        - audiopath
    """
    now = datetime.datetime.now()
    date_str = now.date().isoformat()
    folder_path = os.path.join(base_dir, date_str)
    ensure_dir(folder_path)

    timestamp = now.strftime("%Y%m%d_%H%M%S")
    video_path = os.path.join(folder_path, f"{prefix}_v_{timestamp}.mp4")
    audio_path = os.path.join(folder_path, f"{prefix}_a_{timestamp}.wav")

    return folder_path, video_path, audio_path


def cleanup_old_directories(base_dir: str, retention_days: int) -> int:
    """
    Scans the base directory for YYYY-MM-DD subfolders.
    Deletes subfolders that are older than the retention_days.
    Returns:
        - number of deleted directories
    """
    if not os.path.exists(base_dir):
        return 0

    cutoff = datetime.datetime.now() - datetime.timedelta(days=retention_days)
    deleted_count = 0

    logger.info(
        f"Starting cleanup of recordings older than {retention_days} days (cutoff: {cutoff.date()})."
    )

    try:
        for folder in os.listdir(base_dir):
            folder_path = os.path.join(base_dir, folder)
            if not os.path.isdir(folder_path):
                continue

            try:
                # Try parsing folder name as ISO date (YYYY-MM-DD)
                folder_date = datetime.datetime.strptime(folder, "%Y-%m-%d")
                if folder_date < cutoff:
                    shutil.rmtree(folder_path)
                    logger.info(f"Deleted old recording directory: {folder_path}")
                    deleted_count += 1
            except ValueError:
                # Ignore folders that don't match the YYYY-MM-DD pattern
                logger.debug(f"Skipping non-date directory during cleanup: {folder}")
                continue
    except Exception as e:
        logger.error(f"Error during cleanup of old directories: {e}")

    return deleted_count
