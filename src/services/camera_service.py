"""Camera service stub with graceful degradation.

Implements T022: Create CameraService stub.
Implements Principio 14: robustness — core functions work even if camera fails.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
from pathlib import Path
import asyncio

from src.lib.config import get_config, CameraConfig
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


class CameraError(Exception):
    """Base exception for camera errors."""
    pass


class CameraNotAvailableError(CameraError):
    """Camera is not available."""
    pass


class CameraCaptureError(CameraError):
    """Failed to capture image."""
    pass


@dataclass
class CameraFrame:
    """Represents a camera frame."""
    data: bytes
    width: int
    height: int
    timestamp: float


@dataclass
class CameraStatus:
    """Current camera status."""
    available: bool
    device_index: int
    resolution: tuple[int, int]
    fps: float
    error_message: Optional[str] = None


class CameraService(ABC):
    """Abstract camera service.

    Provides interface for camera operations with graceful degradation.
    """

    @abstractmethod
    async def initialize(self) -> CameraStatus:
        """Initialize camera connection."""
        pass

    @abstractmethod
    async def capture_frame(self) -> Optional[CameraFrame]:
        """Capture a single frame."""
        pass

    @abstractmethod
    async def close(self) -> None:
        """Release camera resources."""
        pass

    @abstractmethod
    def get_status(self) -> CameraStatus:
        """Get current camera status."""
        pass


class OpenCVCameraService(CameraService):
    """OpenCV-based camera implementation.

    Gracefully degrades when camera is unavailable.
    """

    def __init__(self, config: Optional[CameraConfig] = None):
        self._config = config or get_config().camera
        self._camera = None
        self._available = False
        self._status: Optional[CameraStatus] = None

    async def initialize(self) -> CameraStatus:
        """Initialize camera connection."""
        try:
            import cv2

            # Try to open camera
            self._camera = cv2.VideoCapture(self._config.device_index)

            if not self._camera.isOpened():
                self._available = False
                self._status = CameraStatus(
                    available=False,
                    device_index=self._config.device_index,
                    resolution=(0, 0),
                    fps=0.0,
                    error_message="Camera not accessible",
                )
                logger.warning(f"Camera {self._config.device_index} not available")
                return self._status

            # Configure camera
            self._camera.set(cv2.CAP_PROP_FRAME_WIDTH, self._config.width)
            self._camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self._config.height)
            self._camera.set(cv2.CAP_PROP_FPS, self._config.fps)
            self._camera.set(cv2.CAP_PROP_BRIGHTNESS, self._config.brightness)
            self._camera.set(cv2.CAP_PROP_CONTRAST, self._config.contrast)

            actual_width = int(self._camera.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_height = int(self._camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
            actual_fps = self._camera.get(cv2.CAP_PROP_FPS)

            self._available = True
            self._status = CameraStatus(
                available=True,
                device_index=self._config.device_index,
                resolution=(actual_width, actual_height),
                fps=actual_fps,
            )
            logger.info(f"Camera initialized: {actual_width}x{actual_height} @ {actual_fps}fps")
            return self._status

        except ImportError:
            self._available = False
            self._status = CameraStatus(
                available=False,
                device_index=self._config.device_index,
                resolution=(0, 0),
                fps=0.0,
                error_message="OpenCV not installed",
            )
            logger.error("OpenCV not available")
            return self._status

        except Exception as e:
            self._available = False
            self._status = CameraStatus(
                available=False,
                device_index=self._config.device_index,
                resolution=(0, 0),
                fps=0.0,
                error_message=str(e),
            )
            logger.exception("Camera initialization failed")
            return self._status

    async def capture_frame(self) -> Optional[CameraFrame]:
        """Capture a single frame."""
        if not self._available or self._camera is None:
            return None

        try:
            import cv2
            import time

            ret, frame = self._camera.read()
            if not ret:
                logger.warning("Failed to read frame from camera")
                return None

            # Convert to bytes
            _, buffer = cv2.imencode(".jpg", frame)
            data = buffer.tobytes()

            return CameraFrame(
                data=data,
                width=frame.shape[1],
                height=frame.shape[0],
                timestamp=time.time(),
            )

        except Exception as e:
            logger.exception("Frame capture failed")
            return None

    async def close(self) -> None:
        """Release camera resources."""
        if self._camera:
            self._camera.release()
            self._camera = None
            self._available = False
            logger.info("Camera closed")

    def get_status(self) -> CameraStatus:
        """Get current camera status."""
        if self._status is None:
            return CameraStatus(
                available=False,
                device_index=self._config.device_index,
                resolution=(0, 0),
                fps=0.0,
                error_message="Camera not initialized",
            )
        return self._status


# Global camera instance
_camera_service: Optional[CameraService] = None


def get_camera_service() -> CameraService:
    """Get or create the camera service."""
    global _camera_service
    if _camera_service is None:
        _camera_service = OpenCVCameraService()
    return _camera_service


async def initialize_camera() -> CameraStatus:
    """Initialize the global camera service."""
    service = get_camera_service()
    return await service.initialize()
