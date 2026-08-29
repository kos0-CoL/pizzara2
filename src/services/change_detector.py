"""Change detector for automatic capture.

Implements T034: Automatic capture detection for US2.
NOTE: Per spec, the detection method is not predetermined.
This is a placeholder implementation with frame differencing.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Callable
import asyncio

from src.lib.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class ChangeDetectionResult:
    """Result of change detection analysis."""
    change_detected: bool
    confidence: float  # 0.0 to 1.0
    method: str
    details: Optional[str] = None


class ChangeDetector(ABC):
    """Abstract base class for change detection algorithms.

    Subclasses can implement different detection methods:
    - Frame differencing (simple)
    - Motion detection (intermediate)
    - Content-aware (advanced)
    """

    @abstractmethod
    async def analyze(
        self,
        current_frame: bytes,
        previous_frame: Optional[bytes],
    ) -> ChangeDetectionResult:
        """Analyze frame for changes.

        Args:
            current_frame: Current frame data
            previous_frame: Previous frame data (None for first frame)

        Returns:
            ChangeDetectionResult with detection decision
        """
        pass

    @abstractmethod
    def get_name(self) -> str:
        """Get detector name for logging."""
        pass


class FrameDifferenceDetector(ChangeDetector):
    """Simple frame differencing detector.

    Compares current frame with previous frame pixel by pixel.
    Detects changes above a threshold percentage.
    """

    def __init__(
        self,
        threshold: float = 0.05,
        min_pixels_changed: int = 1000,
    ) -> None:
        """
        Args:
            threshold: Minimum percentage of pixels changed (0.0 to 1.0)
            min_pixels_changed: Minimum number of changed pixels
        """
        self._threshold = threshold
        self._min_pixels = min_pixels_changed

    async def analyze(
        self,
        current_frame: bytes,
        previous_frame: Optional[bytes],
    ) -> ChangeDetectionResult:
        """Analyze frames using simple pixel differencing."""
        if previous_frame is None:
            return ChangeDetectionResult(
                change_detected=False,
                confidence=0.0,
                method="frame_difference",
                details="First frame, no comparison available",
            )

        try:
            # Simple byte-level comparison
            # In a real implementation, this would use OpenCV
            if len(current_frame) != len(previous_frame):
                # Different size frames = significant change
                return ChangeDetectionResult(
                    change_detected=True,
                    confidence=0.9,
                    method="frame_difference",
                    details="Frame size changed",
                )

            # Count differing bytes
            diff_count = sum(
                1 for a, b in zip(current_frame, previous_frame) if a != b
            )
            change_ratio = diff_count / max(len(current_frame), 1)

            detected = (
                change_ratio >= self._threshold
                and diff_count >= self._min_pixels
            )

            return ChangeDetectionResult(
                change_detected=detected,
                confidence=min(change_ratio * 2, 1.0),
                method="frame_difference",
                details=f"Changed {diff_count} bytes ({change_ratio:.2%})",
            )

        except Exception as e:
            logger.exception("Frame difference analysis failed")
            return ChangeDetectionResult(
                change_detected=False,
                confidence=0.0,
                method="frame_difference",
                details=f"Error: {e}",
            )

    def get_name(self) -> str:
        return "frame_difference"


class AutomaticCapture:
    """Automatic capture manager.

    Monitors for changes and triggers captures when significant
    changes are detected.
    """

    def __init__(
        self,
        detector: Optional[ChangeDetector] = None,
        cooldown_seconds: float = 2.0,
    ) -> None:
        """
        Args:
            detector: Change detector to use (defaults to FrameDifferenceDetector)
            cooldown_seconds: Minimum time between automatic captures
        """
        self._detector = detector or FrameDifferenceDetector()
        self._cooldown = cooldown_seconds
        self._running = False
        self._last_capture_time = 0.0
        self._previous_frame: Optional[bytes] = None

    async def check_and_capture(
        self,
        frame: bytes,
        sesion_id: int,
        trigger_callback: Callable,
    ) -> Optional[dict]:
        """Check for changes and trigger capture if needed.

        Args:
            frame: Current camera frame
            sesion_id: Session ID for capture
            trigger_callback: Async function to call with image data

        Returns:
            Capture result if triggered, None otherwise
        """
        import time

        # Check cooldown
        now = time.time()
        if now - self._last_capture_time < self._cooldown:
            self._previous_frame = frame  # Still update reference
            return None

        # Analyze for changes
        result = await self._detector.analyze(frame, self._previous_frame)

        if result.change_detected:
            logger.debug(
                f"Change detected ({result.method}): {result.details}"
            )

            # Trigger capture
            from src.models.captura import TriggerType

            captura = await trigger_callback(
                sesion_id=sesion_id,
                image_data=frame,
                trigger_type=TriggerType.AUTOMATICO,
                deteccion_cambio=True,
            )

            self._last_capture_time = now
            self._previous_frame = frame

            return captura

        self._previous_frame = frame
        return None

    def reset(self) -> None:
        """Reset detector state."""
        self._previous_frame = None
        self._last_capture_time = 0.0


# Global instance
_automatic_capture: Optional[AutomaticCapture] = None


def get_automatic_capture() -> AutomaticCapture:
    """Get the automatic capture handler."""
    global _automatic_capture
    if _automatic_capture is None:
        _automatic_capture = AutomaticCapture()
    return _automatic_capture
