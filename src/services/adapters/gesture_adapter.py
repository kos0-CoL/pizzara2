"""Gesture adapter placeholder.

Implements T060: Gesture recognition adapter for US5.
Implements Principio 11: AI components are modular and replaceable.

This is a placeholder. Real implementation requires research on:
- MediaPipe Hands (lightweight, CPU-friendly)
- OpenCV hand tracking
- Custom gesture recognition approaches

Per Principio 5: fallback to conventional interface always available.
Per Principio 14: core functions work without gesture recognition.
"""
from typing import Optional

from src.services.gesture_recognition_service import (
    GestureRecognitionService,
    GestureMatch,
)
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


class GestureAdapter(GestureRecognitionService):
    """Placeholder gesture recognition adapter.

    Logs intent and returns unavailable state.
    Real implementation requires research on gesture recognition methods.
    """

    def __init__(self) -> None:
        self._initialized = False

    def is_available(self) -> bool:
        """Always False until real implementation."""
        return False

    async def initialize(self) -> bool:
        """Initialize — placeholder."""
        if self._initialized:
            return True
        logger.info("GestureAdapter: initialization stub — real implementation pending research")
        self._initialized = True
        return True

    async def process_frame(
        self,
        frame_data: bytes,
        width: int,
        height: int,
    ) -> Optional[GestureMatch]:
        """Process frame — placeholder returns None."""
        return None

    async def train_gesture(
        self,
        gesture_name: str,
        command: str,
        training_data: list[bytes],
    ) -> bool:
        """Train gesture — placeholder returns False."""
        return False

    async def remove_gesture(self, gesture_name: str) -> bool:
        """Remove gesture — placeholder."""
        return False

    def get_registered_gestures(self) -> list[str]:
        """Get registered gestures — empty list."""
        return []
