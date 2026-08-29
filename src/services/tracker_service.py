"""Tracker service abstraction.

Implements T055: Tracking service for US4.
Implements Principio 9: identification and tracking are separate problems.
Implements Principio 10: tracking solution to be investigated before implementation.
Per Principio 14: core functions work without tracking.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from src.lib.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class TrackerState:
    """Current tracking state."""
    teacher_present: bool = False
    teacher_id: Optional[int] = None
    position: Optional[tuple[int, int]] = None  # (x, y) normalized 0-1
    confidence: float = 0.0
    occlusion_count: int = 0


class TrackerService(ABC):
    """Abstract teacher tracking service.

    Tracks teacher position during sessions.
    Per Principio 9: separate from facial recognition.
    Per Principio 10: method not predetermined, placeholder implementation.
    """

    @abstractmethod
    async def initialize(self) -> bool:
        """Initialize tracking system.

        Returns:
            True if initialized successfully
        """
        pass

    @abstractmethod
    async def track_frame(
        self,
        frame_data: bytes,
        width: int,
        height: int,
        teacher_id: Optional[int] = None,
    ) -> TrackerState:
        """Process a frame and update tracking state.

        Args:
            frame_data: Camera frame bytes
            width: Frame width
            height: Frame height
            teacher_id: Known teacher ID for tracking continuity

        Returns:
            Current TrackerState
        """
        pass

    @abstractmethod
    async def recover_tracking(self, last_known_state: TrackerState) -> TrackerState:
        """Attempt to recover tracking after temporary loss.

        Args:
            last_known_state: Last known state before tracking loss

        Returns:
            Updated TrackerState
        """
        pass

    @abstractmethod
    async def close(self) -> None:
        """Release tracking resources."""
        pass

    @abstractmethod
    def is_tracking(self) -> bool:
        """Check if currently tracking."""
        pass

    @abstractmethod
    def get_current_state(self) -> TrackerState:
        """Get current tracking state."""
        pass


class UnavailableTrackerService(TrackerService):
    """Fallback when tracker is not available.

    Per Principio 14: core functions work without tracking.
    """

    async def initialize(self) -> bool:
        return False

    async def track_frame(
        self,
        frame_data: bytes,
        width: int,
        height: int,
        teacher_id: Optional[int] = None,
    ) -> TrackerState:
        return TrackerState()

    async def recover_tracking(self, last_known_state: TrackerState) -> TrackerState:
        return TrackerState()

    async def close(self) -> None:
        pass

    def is_tracking(self) -> bool:
        return False

    def get_current_state(self) -> TrackerState:
        return TrackerState()


# Global tracker instance
_tracker_service: Optional[TrackerService] = None


def get_tracker_service() -> TrackerService:
    """Get the configured tracker service.

    Returns UnavailableTrackerService if no implementation available.
    Per Principio 10: tracking method not predetermined.
    """
    global _tracker_service
    if _tracker_service is None:
        try:
            from src.services.adapters.tracker_adapter import TrackerAdapter
            _tracker_service = TrackerAdapter()
        except ImportError:
            logger.info("Tracker adapter not found, using unavailable fallback")
            _tracker_service = UnavailableTrackerService()
        except Exception as e:
            logger.warning(f"Failed to load tracker adapter: {e}")
            _tracker_service = UnavailableTrackerService()
    return _tracker_service


def reset_tracker_service() -> None:
    """Reset the tracker (useful for testing)."""
    global _tracker_service
    _tracker_service = None
