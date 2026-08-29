"""Facial recognition service abstraction.

Implements T051: Facial recognition service for US4.
Implements Principio 11: AI components must be modular and replaceable.
Implements Principio 16: store descriptors, not raw images.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from src.lib.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class FaceDescriptor:
    """Face embedding/descriptor vector.

    Per Principio 16: descriptors are stored, not raw images.
    Stored as base64-encoded JSON of float list.
    """
    teacher_id: int
    descriptor: list[float]  # 128-d face embedding
    timestamp: float

    def to_storage_format(self) -> str:
        """Serialize for database storage."""
        import json
        return json.dumps({
            "teacher_id": self.teacher_id,
            "descriptor": self.descriptor,
            "timestamp": self.timestamp,
        })

    @classmethod
    def from_storage_format(cls, data: str) -> "FaceDescriptor":
        """Deserialize from database storage."""
        import json
        parsed = json.loads(data)
        return cls(
            teacher_id=parsed["teacher_id"],
            descriptor=parsed["descriptor"],
            timestamp=parsed["timestamp"],
        )


@dataclass
class RecognitionResult:
    """Result of face recognition."""
    recognized: bool
    teacher_id: Optional[int] = None
    confidence: float = 0.0  # 0.0 to 1.0
    method: str = "unknown"


class FacialRecognitionService(ABC):
    """Abstract facial recognition service.

    Implementations must provide actual face recognition.
    Per Principio 16: only store descriptors, not images.
    """

    @abstractmethod
    async def register_teacher(
        self,
        teacher_id: int,
        name: str,
    ) -> bool:
        """Begin teacher registration process.

        Args:
            teacher_id: Teacher profile ID
            name: Teacher name for guided capture

        Returns:
            True if registration started successfully
        """
        pass

    @abstractmethod
    async def add_face_sample(
        self,
        teacher_id: int,
        image_data: bytes,
    ) -> bool:
        """Add a face sample for teacher.

        Args:
            teacher_id: Teacher profile ID
            image_data: Face image bytes

        Returns:
            True if sample was added
        """
        pass

    @abstractmethod
    async def finalize_registration(self, teacher_id: int) -> bool:
        """Finalize teacher registration after sufficient samples.

        Args:
            teacher_id: Teacher profile ID

        Returns:
            True if registration completed
        """
        pass

    @abstractmethod
    async def identify(
        self,
        image_data: bytes,
        threshold: float = 0.6,
    ) -> RecognitionResult:
        """Identify teacher from face image.

        Args:
            image_data: Face image bytes
            threshold: Recognition threshold (0.0 to 1.0)

        Returns:
            RecognitionResult with teacher_id if recognized
        """
        pass

    @abstractmethod
    async def remove_teacher(self, teacher_id: int) -> bool:
        """Remove teacher from facial recognition registry.

        Args:
            teacher_id: Teacher profile ID

        Returns:
            True if removed
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if facial recognition is available."""
        pass

    @abstractmethod
    def get_sample_count(self, teacher_id: int) -> int:
        """Get number of samples collected for teacher."""
        pass


class UnavailableFacialRecognitionService(FacialRecognitionService):
    """Fallback when facial recognition is not available.

    Per Principio 14: core functions work without facial recognition.
    """

    async def register_teacher(self, teacher_id: int, name: str) -> bool:
        logger.warning(f"Facial recognition unavailable, cannot register teacher {teacher_id}")
        return False

    async def add_face_sample(self, teacher_id: int, image_data: bytes) -> bool:
        return False

    async def finalize_registration(self, teacher_id: int) -> bool:
        return False

    async def identify(self, image_data: bytes, threshold: float = 0.6) -> RecognitionResult:
        return RecognitionResult(recognized=False, method="unavailable")

    async def remove_teacher(self, teacher_id: int) -> bool:
        return False

    def is_available(self) -> bool:
        return False

    def get_sample_count(self, teacher_id: int) -> int:
        return 0


# Global service instance
_facial_service: Optional[FacialRecognitionService] = None


def get_facial_recognition_service() -> FacialRecognitionService:
    """Get the configured facial recognition service.

    Returns UnavailableFacialRecognitionService if no implementation available.
    """
    global _facial_service
    if _facial_service is None:
        try:
            from src.services.adapters.face_recognition_adapter import FaceRecognitionAdapter
            _facial_service = FaceRecognitionAdapter()
            if not _facial_service.is_available():
                logger.warning("Face recognition adapter not available, using unavailable fallback")
                _facial_service = UnavailableFacialRecognitionService()
        except ImportError:
            logger.info("Face recognition adapter not found, using unavailable fallback")
            _facial_service = UnavailableFacialRecognitionService()
        except Exception as e:
            logger.warning(f"Failed to load face recognition adapter: {e}")
            _facial_service = UnavailableFacialRecognitionService()
    return _facial_service


def reset_facial_recognition_service() -> None:
    """Reset the service (useful for testing)."""
    global _facial_service
    _facial_service = None
