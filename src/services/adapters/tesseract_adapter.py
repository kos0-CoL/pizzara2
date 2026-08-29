"""Tesseract OCR adapter.

Implements T043: TesseractOCRAdapter for US3.
Implements Principio 11: modular/replaceable AI components.
"""
import asyncio
import tempfile
from pathlib import Path
from typing import Optional

from src.services.ocr_service import OCRService, OCRResult
from src.lib.config import get_config
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


class TesseractOCRAdapter(OCRService):
    """Tesseract OCR implementation.

    Uses pytesseract with OpenCV for image preprocessing.
    """

    def __init__(self, tesseract_path: Optional[str] = None) -> None:
        """
        Args:
            tesseract_path: Optional custom path to Tesseract executable
        """
        self._tesseract_path = tesseract_path or get_config().ocr.tesseract_path
        self._available: Optional[bool] = None

    def is_available(self) -> bool:
        """Check if Tesseract is available."""
        if self._available is not None:
            return self._available

        try:
            import pytesseract
            if self._tesseract_path:
                pytesseract.pytesseract.tesseract_cmd = self._tesseract_path
            # Try to get version
            pytesseract.get_tesseract_version()
            self._available = True
            logger.info("Tesseract OCR is available")
        except Exception as e:
            self._available = False
            logger.warning(f"Tesseract OCR not available: {e}")

        return self._available

    async def process_image(
        self,
        image_path: Path,
        language: str = "spa",
    ) -> OCRResult:
        """Process image file with Tesseract OCR."""
        return await asyncio.to_thread(self._process_sync, image_path, language)

    async def process_bytes(
        self,
        image_data: bytes,
        language: str = "spa",
    ) -> OCRResult:
        """Process image bytes with Tesseract OCR."""
        # Write to temp file
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(image_data)
            temp_path = Path(f.name)

        try:
            return await self.process_image(temp_path, language)
        finally:
            temp_path.unlink(missing_ok=True)

    def _process_sync(self, image_path: Path, language: str) -> OCRResult:
        """Synchronous OCR processing."""
        import cv2
        import numpy as np
        import pytesseract

        try:
            # Read image
            img = cv2.imread(str(image_path))
            if img is None:
                return OCRResult(
                    text="",
                    confidence=0.0,
                    language=language,
                    metadata={"error": "Failed to read image"},
                )

            # Preprocess for better OCR
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            # Apply threshold to get black and white image
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

            # Get OCR data with bounding boxes
            custom_config = f"--oem 3 --psm 6 -l {language}"
            data = pytesseract.image_to_data(
                binary,
                config=custom_config,
                output_type=pytesseract.Output.DICT,
            )

            # Extract text and confidence
            texts = []
            confidences = []
            boxes = []

            for i, text in enumerate(data["text"]):
                conf = float(data["conf"][i])
                if conf > 0:  # Filter out empty/noise
                    texts.append(text)
                    confidences.append(conf)
                    boxes.append({
                        "text": text,
                        "confidence": conf,
                        "x": data["left"][i],
                        "y": data["top"][i],
                        "width": data["width"][i],
                        "height": data["height"][i],
                    })

            # Calculate overall confidence
            avg_confidence = sum(confidences) / len(confidences) / 100.0 if confidences else 0.0

            # Reconstruct text
            full_text = " ".join(texts)

            return OCRResult(
                text=full_text,
                confidence=avg_confidence,
                language=language,
                bounding_boxes=boxes if boxes else None,
                metadata={
                    "word_count": len(texts),
                    "avg_confidence_raw": sum(confidences) / len(confidences) if confidences else 0,
                },
            )

        except Exception as e:
            logger.exception(f"Tesseract OCR failed: {e}")
            return OCRResult(
                text="",
                confidence=0.0,
                language=language,
                metadata={"error": str(e)},
            )
