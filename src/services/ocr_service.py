"""OCR service abstraction.

Implements T042: OCR service abstraction for US3.
Implements Principio 11: AI components must be modular and replaceable.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
from pathlib import Path

from src.lib.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class OCRResult:
    """Result of OCR processing."""
    text: str
    confidence: float  # 0.0 to 1.0
    language: str
    bounding_boxes: Optional[list[dict]] = None  # Optional per-word position data
    metadata: Optional[dict] = None  # Additional OCR metadata


class OCRService(ABC):
    """Abstract OCR service.

    Implementations must provide actual OCR functionality.
    """

    @abstractmethod
    async def process_image(
        self,
        image_path: Path,
        language: str = "spa",
    ) -> OCRResult:
        """Process an image and extract text.

        Args:
            image_path: Path to image file
            language: ISO 639-1 language code

        Returns:
            OCRResult with extracted text and confidence
        """
        pass

    @abstractmethod
    async def process_bytes(
        self,
        image_data: bytes,
        language: str = "spa",
    ) -> OCRResult:
        """Process image from bytes and extract text.

        Args:
            image_data: Raw image bytes
            language: ISO 639-1 language code

        Returns:
            OCRResult with extracted text and confidence
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if OCR service is available."""
        pass


class UnavailableOCRService(OCRService):
    """Fallback OCR service when no implementation is available."""

    async def process_image(self, image_path: Path, language: str = "spa") -> OCRResult:
        """Return empty result."""
        logger.warning(f"OCR service unavailable, returning empty result for {image_path}")
        return OCRResult(
            text="",
            confidence=0.0,
            language=language,
            metadata={"error": "OCR service unavailable"},
        )

    async def process_bytes(self, image_data: bytes, language: str = "spa") -> OCRResult:
        """Return empty result."""
        return OCRResult(
            text="",
            confidence=0.0,
            language=language,
            metadata={"error": "OCR service unavailable"},
        )

    def is_available(self) -> bool:
        """Always returns False."""
        return False


# Global OCR service instance
_ocr_service: Optional[OCRService] = None


def get_ocr_service() -> OCRService:
    """Get the configured OCR service.

    Returns an implementation if available, otherwise UnavailableOCRService.
    """
    global _ocr_service
    if _ocr_service is None:
        # Try to load Tesseract adapter
        try:
            from src.services.adapters.tesseract_adapter import TesseractOCRAdapter
            _ocr_service = TesseractOCRAdapter()
            if not _ocr_service.is_available():
                logger.warning("Tesseract not available, using unavailable fallback")
                _ocr_service = UnavailableOCRService()
        except Exception as e:
            logger.warning(f"Failed to load Tesseract adapter: {e}")
            _ocr_service = UnavailableOCRService()
    return _ocr_service


def reset_ocr_service() -> None:
    """Reset the OCR service (useful for testing)."""
    global _ocr_service
    _ocr_service = None
