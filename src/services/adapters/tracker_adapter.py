"""Tracker adapter placeholder.

Implements T055: Tracking service for US4.
Implements Principio 9: identification and tracking are separate problems.
Implements Principio 10: tracking solution to be investigated before implementation.

Per Principio 10, this is a placeholder. Real implementation requires
researching alternatives (ByteTrack, BoT-SORT, DeepSORT, OC-SORT, etc.)
before choosing a tracking method.
"""
import asyncio
from typing import Optional

from src.services.tracker_service import TrackerService, TrackerState
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


class TrackerAdapter(TrackerService):
    """Placeholder tracker adapter.

    Per Principio 10: tracking technology not predetermined.
    This stub logs the intent and returns unavailable state.
    Real implementation requires investigating:
    - ByteTrack, BoT-SORT, DeepSORT, OC-SORT
    - OpenCV tracking methods (KCF, CSRT, MOSSE)
    - Simpler motion-based tracking as fallback

    Until then, tracking is not available but sessions work without it.
    Per Principio 14: core functions work without tracking.
    """

    def __init__(self) -> None:
        self._initialized = False

    async def initialize(self) -> bool:
        """Initialize tracking system."""
        if self._initialized:
            return True

        logger.info("TrackerAdapter: initialization stub — real implementation pending Principio 10 research")
        self._initialized = True
        return True  # Return True to not block session operations

    async def track_frame(
        self,
        frame_data: bytes,
        width: int,
        height: int,
        teacher_id: Optional[int] = None,
    ) -> TrackerState:
        """Process frame — placeholder returns empty state."""
        return TrackerState()

    async def recover_tracking(self, last_known_state: TrackerState) -> TrackerState:
        """Attempt recovery — placeholder."""
        return TrackerState()

    async def close(self) -> None:
        """Release resources."""
        pass

    def is_tracking(self) -> bool:
        """Always False until real implementation."""
        return False

    def get_current_state(self) -> TrackerState:
        """Return empty state."""
        return TrackerState()
