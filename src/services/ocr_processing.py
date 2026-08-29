"""OCR processing service.

Implements T044: Confidence classification and OCR result storage.
Implements T045: Store OCR results in ResultadoOCR model.
Implements T046: Integrate OCR into capture workflow.
Implements T048: Handle OCR failures gracefully (Principio 14).
"""
from dataclasses import dataclass
from typing import Optional
from pathlib import Path

from src.models.resultado_ocr import ResultadoOCR, ContentClassification
from src.models.database import get_transaction
from src.services.ocr_service import get_ocr_service, OCRResult
from src.services.capture_service import get_capture_service
from src.lib.config import get_config
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class OCRProcessingResult:
    """Result of OCR processing pipeline."""
    success: bool
    captura_id: int
    ocr_result: Optional[ResultadoOCR] = None
    error: Optional[str] = None


class OCRProcessingService:
    """Service for OCR processing pipeline.

    Integrates OCR service with capture workflow.
    Handles failures gracefully per Principio 14.
    """

    def __init__(self) -> None:
        self._ocr_service = get_ocr_service()
        self._capture_service = get_capture_service()
        self._config = get_config().ocr

    def classify_content(self, confidence: float) -> ContentClassification:
        """Classify content based on confidence score.

        Args:
            confidence: Confidence score (0.0 to 1.0)

        Returns:
            ContentClassification based on thresholds
        """
        if confidence >= self._config.confidence_threshold_high:
            return ContentClassification.DETECTADO
        elif confidence >= self._config.confidence_threshold_low:
            return ContentClassification.INCIERTO
        else:
            return ContentClassification.NO_RECONOCIDO

    async def process_capture(
        self,
        captura_id: int,
    ) -> OCRProcessingResult:
        """Process a capture and store OCR results.

        Args:
            captura_id: Capture ID to process

        Returns:
            OCRProcessingResult with success status
        """
        # Get capture
        captura = await self._capture_service.get_capture(captura_id)
        if not captura:
            return OCRProcessingResult(
                success=False,
                captura_id=captura_id,
                error=f"Capture {captura_id} not found",
            )

        # Get image path
        image_path = Path(captura.ruta_imagen_original)
        if not image_path.exists():
            return OCRProcessingResult(
                success=False,
                captura_id=captura_id,
                error=f"Image file not found: {image_path}",
            )

        # Check if OCR is available
        if not self._ocr_service.is_available():
            logger.warning(f"OCR not available for capture {captura_id}")
            return OCRProcessingResult(
                success=False,
                captura_id=captura_id,
                error="OCR service not available",
            )

        try:
            # Process with OCR
            ocr_result = await self._ocr_service.process_image(
                image_path=image_path,
                language=self._config.language,
            )

            # Classify content
            classification = self.classify_content(ocr_result.confidence)

            # Create ResultadoOCR
            resultado = ResultadoOCR(
                captura_id=captura_id,
                texto_reconocido=ocr_result.text,
                confianza_general=ocr_result.confidence,
                idioma=self._config.language,
                clasificacion=classification,
                metadatos_ocr=ocr_result.metadata,
            )

            # Store in database
            await self._store_ocr_result(resultado)

            logger.info(
                f"OCR processed for capture {captura_id}: "
                f"conf={ocr_result.confidence:.2f}, "
                f"class={classification.value}"
            )

            return OCRProcessingResult(
                success=True,
                captura_id=captura_id,
                ocr_result=resultado,
            )

        except Exception as e:
            logger.exception(f"OCR processing failed for capture {captura_id}")
            return OCRProcessingResult(
                success=False,
                captura_id=captura_id,
                error=str(e),
            )

    async def process_capture_bytes(
        self,
        captura_id: int,
        image_data: bytes,
    ) -> OCRProcessingResult:
        """Process capture from image bytes (no file required).

        Args:
            captura_id: Capture ID
            image_data: Image bytes

        Returns:
            OCRProcessingResult
        """
        if not self._ocr_service.is_available():
            return OCRProcessingResult(
                success=False,
                captura_id=captura_id,
                error="OCR service not available",
            )

        try:
            ocr_result = await self._ocr_service.process_bytes(
                image_data=image_data,
                language=self._config.language,
            )

            classification = self.classify_content(ocr_result.confidence)

            resultado = ResultadoOCR(
                captura_id=captura_id,
                texto_reconocido=ocr_result.text,
                confianza_general=ocr_result.confidence,
                idioma=self._config.language,
                clasificacion=classification,
                metadatos_ocr=ocr_result.metadata,
            )

            await self._store_ocr_result(resultado)

            return OCRProcessingResult(
                success=True,
                captura_id=captura_id,
                ocr_result=resultado,
            )

        except Exception as e:
            logger.exception(f"OCR processing failed for capture {captura_id}")
            return OCRProcessingResult(
                success=False,
                captura_id=captura_id,
                error=str(e),
            )

    async def _store_ocr_result(self, resultado: ResultadoOCR) -> None:
        """Store OCR result in database."""
        async with get_transaction() as conn:
            cursor = await conn.execute(
                """INSERT INTO resultado_ocr
                   (captura_id, texto_reconocido, confianza_general,
                    idioma, clasificacion, metadatos_ocr)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    resultado.captura_id,
                    resultado.texto_reconocido,
                    resultado.confianza_general,
                    resultado.idioma,
                    resultado.clasificacion.value,
                    str(resultado.metadatos_ocr) if resultado.metadatos_ocr else None,
                ),
            )
            await conn.commit()
            resultado.id = cursor.lastrowid

    async def get_ocr_result(self, captura_id: int) -> Optional[ResultadoOCR]:
        """Get OCR result for a capture."""
        from src.models.database import get_db

        db = await get_db()
        async with db.execute(
            "SELECT * FROM resultado_ocr WHERE captura_id = ?",
            (captura_id,),
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return ResultadoOCR.from_row(dict(row))
            return None

    async def batch_process(
        self,
        captura_ids: list[int],
    ) -> dict[int, OCRProcessingResult]:
        """Process multiple captures in batch.

        Args:
            captura_ids: List of capture IDs to process

        Returns:
            Dict mapping captura_id to result
        """
        results = {}
        for captura_id in captura_ids:
            results[captura_id] = await self.process_capture(captura_id)
        return results


# Global service instance
_ocr_processing: Optional[OCRProcessingService] = None


def get_ocr_processing_service() -> OCRProcessingService:
    """Get the OCR processing service."""
    global _ocr_processing
    if _ocr_processing is None:
        _ocr_processing = OCRProcessingService()
    return _ocr_processing
