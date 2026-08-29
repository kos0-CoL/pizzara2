"""Storage service for image file management.

Implements T024: Add storage service for image file management.
Implements Principio 12: preserve original images without destructive modifications.
"""
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional
import hashlib
import shutil

from src.lib.config import get_config, StorageConfig
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


class StorageError(Exception):
    """Storage operation error."""
    pass


class StorageSpaceError(StorageError):
    """Insufficient storage space."""
    pass


@dataclass
class StorageStats:
    """Storage statistics."""
    total_bytes: int
    used_bytes: int
    available_bytes: int
    file_count: int


class StorageService:
    """Service for managing image storage.

    Implements Principio 12: original images are preserved without modification.
    """

    def __init__(self, config: Optional[StorageConfig] = None):
        self._config = config or get_config().storage
        self._ensure_directories()

    def _ensure_directories(self) -> None:
        """Ensure storage directories exist."""
        self._config.data_dir.mkdir(parents=True, exist_ok=True)
        self._config.captures_dir.mkdir(parents=True, exist_ok=True)

    def get_session_dir(self, session_id: int) -> Path:
        """Get directory for session captures."""
        session_dir = self._config.captures_dir / str(session_id)
        session_dir.mkdir(parents=True, exist_ok=True)
        return session_dir

    def save_image(
        self,
        session_id: int,
        image_data: bytes,
        trigger_type: str,
        timestamp: Optional[datetime] = None,
        suffix: str = "original",
    ) -> Path:
        """Save an image to storage.

        Args:
            session_id: Associated session ID
            image_data: Raw image bytes
            trigger_type: How capture was triggered (manual, automatico, programado)
            timestamp: Capture timestamp (defaults to now)
            suffix: Image suffix (original, processed)

        Returns:
            Path to saved image

        Raises:
            StorageError: If save fails
        """
        if timestamp is None:
            timestamp = datetime.utcnow()

        session_dir = self.get_session_dir(session_id)

        # Generate filename: {timestamp}_{trigger_type}_{suffix}.jpg
        filename = f"{timestamp.strftime('%Y%m%d_%H%M%S')}_{trigger_type}_{suffix}.jpg"
        filepath = session_dir / filename

        try:
            filepath.write_bytes(image_data)
            logger.debug(f"Saved image: {filepath}")
            return filepath
        except Exception as e:
            logger.exception(f"Failed to save image: {filepath}")
            raise StorageError(f"Failed to save image: {e}")

    def copy_original_for_processing(
        self,
        original_path: Path,
        session_id: int,
    ) -> Path:
        """Copy original image for processing (preserves original).

        Args:
            original_path: Path to original image
            session_id: Session ID

        Returns:
            Path to copied image for processing
        """
        session_dir = self.get_session_dir(session_id)
        original_name = original_path.stem
        processed_path = session_dir / f"{original_name}_processed.jpg"

        shutil.copy2(original_path, processed_path)
        logger.debug(f"Copied for processing: {original_path} -> {processed_path}")
        return processed_path

    def delete_session_files(self, session_id: int) -> int:
        """Delete all files for a session.

        Args:
            session_id: Session ID

        Returns:
            Number of files deleted
        """
        session_dir = self._config.captures_dir / str(session_id)
        if not session_dir.exists():
            return 0

        count = 0
        for filepath in session_dir.iterdir():
            if filepath.is_file():
                filepath.unlink()
                count += 1

        # Remove empty directory
        if count > 0:
            try:
                session_dir.rmdir()
            except OSError:
                pass  # Directory not empty or doesn't exist

        logger.info(f"Deleted {count} files for session {session_id}")
        return count

    def get_image_hash(self, filepath: Path) -> str:
        """Get MD5 hash of an image file."""
        return hashlib.md5(filepath.read_bytes()).hexdigest()

    def get_stats(self) -> StorageStats:
        """Get storage statistics."""
        total = self._config.max_storage_gb * 1024 * 1024 * 1024
        used = 0
        file_count = 0

        if self._config.captures_dir.exists():
            for filepath in self._config.captures_dir.rglob("*"):
                if filepath.is_file():
                    used += filepath.stat().st_size
                    file_count += 1

        return StorageStats(
            total_bytes=total,
            used_bytes=used,
            available_bytes=max(0, total - used),
            file_count=file_count,
        )

    def check_available_space(self, required_bytes: int) -> bool:
        """Check if required space is available."""
        stats = self.get_stats()
        return stats.available_bytes >= required_bytes

    def verify_image_exists(self, filepath: str) -> bool:
        """Verify an image file exists."""
        return Path(filepath).exists()


# Global storage instance
_storage_service: Optional[StorageService] = None


def get_storage_service() -> StorageService:
    """Get the global storage service."""
    global _storage_service
    if _storage_service is None:
        _storage_service = StorageService()
    return _storage_service
