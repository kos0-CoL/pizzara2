"""Gesture recognition service abstraction.

Implements T060: Gesture recognition service abstraction for US5.
Implements Principio 11: AI components are modular and replaceable.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from src.lib.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class GestureMatch:
    """Result of gesture recognition."""
    gesture_name: str
    confidence: float  # 0.0 to 1.0
    command: str  # e.g. "CAPTURAR_MANUAL"
    detected: bool


class GestureRecognitionService(ABC):
    """Abstract gesture recognition service.

    Implementations must provide actual gesture recognition.
    Per Principio 11: modular and replaceable.
    Per Principio 5: fallback to conventional interface always available.
    """

    @abstractmethod
    async def initialize(self) -> bool:
        """Initialize gesture recognition system.

        Returns:
            True if initialized successfully
        """
        pass

    @abstractmethod
    async def process_frame(
        self,
        frame_data: bytes,
        width: int,
        height: int,
    ) -> Optional[GestureMatch]:
        """Process a frame for gesture recognition.

        Args:
            frame_data: Camera frame bytes
            width: Frame width
            height: Frame height

        Returns:
            GestureMatch if gesture detected, None otherwise
        """
        pass

    @abstractmethod
    async def train_gesture(
        self,
        gesture_name: str,
        command: str,
        training_data: list[bytes],
    ) -> bool:
        """Train a new gesture.

        Args:
            gesture_name: Name for the gesture
            command: System command to associate
            training_data: List of frame samples

        Returns:
            True if training succeeded
        """
        pass

    @abstractmethod
    async def remove_gesture(self, gesture_name: str) -> bool:
        """Remove a trained gesture.

        Args:
            gesture_name: Name of gesture to remove

        Returns:
            True if removed
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if gesture recognition is available."""
        pass

    @abstractmethod
    def get_registered_gestures(self) -> list[str]:
        """Get list of registered gesture names."""
        pass


class UnavailableGestureRecognitionService(GestureRecognitionService):
    """Fallback when gesture recognition is not available.

    Per Principio 5 and Principio 14: core functions work without gestures.
    Conventional interface always available as fallback.
    """

    async def initialize(self) -> bool:
        return False

    async def process_frame(
        self,
        frame_data: bytes,
        width: int,
        height: int,
    ) -> Optional[GestureMatch]:
        return None

    async def train_gesture(
        self,
        gesture_name: str,
        command: str,
        training_data: list[bytes],
    ) -> bool:
        return False

    async def remove_gesture(self, gesture_name: str) -> bool:
        return False

    def is_available(self) -> bool:
        return False

    def get_registered_gestures(self) -> list[str]:
        return []


# Global service instance
_gesture_service: Optional[GestureRecognitionService] = None


def get_gesture_recognition_service() -> GestureRecognitionService:
    """Get the configured gesture recognition service.

    Returns UnavailableGestureRecognitionService if no implementation available.
    """
    global _gesture_service
    if _gesture_service is None:
        try:
            from src.services.adapters.gesture_adapter import GestureAdapter
            _gesture_service = GestureAdapter()
            if not _gesture_service.is_available():
                logger.warning("Gesture adapter not available, using unavailable fallback")
                _gesture_service = UnavailableGestureRecognitionService()
        except ImportError:
            logger.info("Gesture adapter not found, using unavailable fallback")
            _gesture_service = UnavailableGestureRecognitionService()
        except Exception as e:
            logger.warning(f"Failed to load gesture adapter: {e}")
            _gesture_service = UnavailableGestureRecognitionService()
    return _gesture_service


def reset_gesture_recognition_service() -> None:
    """Reset the service (useful for testing)."""
    global _gesture_service
    _gesture_service = None
