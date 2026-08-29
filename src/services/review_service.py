"""Review service for capture and OCR correction.

Implements T075: ReviewService for US7.
Implements T077: OCR correction workflow with persistence.
Implements T078: Manual review marking.
Implements T079: Corrections override automatic OCR in reports.
Implements T080: Audit trail for corrections.
"""
from datetime import datetime
from typing import Optional, Sequence

from src.models.database import get_db, get_transaction
from src.models.captura import Captura
from src.models.resultado_ocr import ResultadoOCR
from src.services.report_service import get_report_service
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


class ReviewService:
    """Service for reviewing captures and correcting OCR results.

    Per SC-004: corrections override OCR in 100% of future reports.
    """

    async def get_captures_for_review(
        self,
        session_id: int,
    ) -> Sequence[Captura]:
        """Get all captures for a session."""
        db = await get_db()
        async with db.execute(
            "SELECT * FROM captura WHERE sesion_id = ? ORDER BY timestamp",
            (session_id,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [Captura.from_row(dict(row)) for row in rows]

    async def get_capture_with_ocr(
        self,
        captura_id: int,
    ) -> Optional[tuple[Captura, Optional[ResultadoOCR]]]:
        """Get capture with its OCR result."""
        db = await get_db()

        async with db.execute(
            "SELECT * FROM captura WHERE id = ?",
            (captura_id,),
        ) as cursor:
            row = await cursor.fetchone()
            if not row:
                return None
            captura = Captura.from_row(dict(row))

        async with db.execute(
            "SELECT * FROM resultado_ocr WHERE captura_id = ?",
            (captura_id,),
        ) as cursor:
            row = await cursor.fetchone()
            ocr = ResultadoOCR.from_row(dict(row)) if row else None

        return captura, ocr

    async def apply_correction(
        self,
        captura_id: int,
        corrected_text: str,
        corrector_name: str,
        corrector_type: str = "teacher",
    ) -> Optional[ResultadoOCR]:
        """Apply human correction to OCR result.

        Per SC-004: correction overrides OCR in all future reports.
        """
        db = await get_db()

        # Find or create OCR result
        async with db.execute(
            "SELECT * FROM resultado_ocr WHERE captura_id = ?",
            (captura_id,),
        ) as cursor:
            row = await cursor.fetchone()

        if row:
            ocr = ResultadoOCR.from_row(dict(row))
        else:
            # Create placeholder if no OCR exists
            ocr = ResultadoOCR(captura_id=captura_id)

        # Apply correction
        ocr.correccion_texto = corrected_text
        ocr.corregido_por = f"{corrector_type}:{corrector_name}"
        ocr.corregido_en = datetime.utcnow()

        # Save to database
        async with get_transaction() as conn:
            if ocr.id:
                await conn.execute(
                    """UPDATE resultado_ocr
                       SET correccion_texto = ?,
                           corregido_por = ?,
                           corregido_en = ?
                       WHERE id = ?""",
                    (ocr.correccion_texto, ocr.corregido_por, ocr.corregido_en, ocr.id),
                )
            else:
                cursor = await conn.execute(
                    """INSERT INTO resultado_ocr
                       (captura_id, texto_reconocido, confianza_general, idioma, clasificacion, correccion_texto, corregido_por, corregido_en)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        captura_id,
                        "",
                        0.0,
                        "spa",
                        "detectado",
                        ocr.correccion_texto,
                        ocr.corregido_por,
                        ocr.corregido_en,
                    ),
                )
                ocr.id = cursor.lastrowid

        # Log audit trail
        await self._log_audit(
            captura_id=captura_id,
            action="correction_applied",
            details={
                "corrector": ocr.corregido_por,
                "text_length": len(corrected_text),
            },
        )

        logger.info(f"OCR correction applied for capture {captura_id}")
        return ocr

    async def clear_correction(self, captura_id: int) -> bool:
        """Remove correction, restoring original OCR."""
        db = await get_db()

        async with db.execute(
            "SELECT * FROM resultado_ocr WHERE captura_id = ?",
            (captura_id,),
        ) as cursor:
            row = await cursor.fetchone()
            if not row:
                return False

        ocr = ResultadoOCR.from_row(dict(row))

        await self._log_audit(
            captura_id=captura_id,
            action="correction_cleared",
            details={"previous_corrector": ocr.corregido_por},
        )

        async with get_transaction() as conn:
            await conn.execute(
                """UPDATE resultado_ocr
                   SET correccion_texto = NULL,
                       corregido_por = NULL,
                       corregido_en = NULL
                   WHERE id = ?""",
                (ocr.id,),
            )

        logger.info(f"Correction cleared for capture {captura_id}")
        return True

    async def mark_for_review(
        self,
        captura_id: int,
        marker_name: str,
        notes: Optional[str] = None,
    ) -> None:
        """Mark a capture for manual review."""
        db = await get_db()
        await self._log_audit(
            captura_id=captura_id,
            action="marked_for_review",
            details={
                "marker": marker_name,
                "notes": notes,
            },
        )
        logger.info(f"Capture {captura_id} marked for review")

    async def get_audit_trail(
        self,
        captura_id: Optional[int] = None,
        session_id: Optional[int] = None,
    ) -> list[dict]:
        """Get audit trail for corrections."""
        db = await get_db()

        if captura_id:
            async with db.execute(
                """SELECT * FROM sesion_evento
                   WHERE tipo LIKE 'ocr_%' AND datos LIKE ?
                   ORDER BY timestamp DESC""",
                (f"%{captura_id}%",),
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

        if session_id:
            async with db.execute(
                """SELECT se.* FROM sesion_evento se
                   JOIN captura c ON se.sesion_id = c.sesion_id
                   WHERE se.tipo LIKE 'ocr_%' AND se.sesion_id = ?
                   ORDER BY se.timestamp DESC""",
                (session_id,),
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

        return []

    async def get_uncertain_captures(
        self,
        session_id: int,
    ) -> list[tuple[Captura, ResultadoOCR]]:
        """Get captures with uncertain OCR results."""
        db = await get_db()
        async with db.execute(
            """SELECT c.*, r.id as ocr_id, r.texto_reconocido, r.confianza_general,
                      r.clasificacion, r.correccion_texto, r.corregido_por
               FROM captura c
               JOIN resultado_ocr r ON c.id = r.captura_id
               WHERE c.sesion_id = ? AND r.clasificacion = 'incierto'
               ORDER BY c.timestamp""",
            (session_id,),
        ) as cursor:
            rows = await cursor.fetchall()
            result = []
            for row in rows:
                captura = Captura.from_row(dict(row))
                ocr = ResultadoOCR(
                    captura_id=captura.id,
                    texto_reconocido=row["texto_reconocido"],
                    confianza_general=row["confianza_general"],
                    clasificacion=row["clasificacion"],
                    correccion_texto=row["correccion_texto"],
                    corregido_por=row["corregido_por"],
                )
                result.append((captura, ocr))
            return result

    async def _log_audit(
        self,
        captura_id: int,
        action: str,
        details: dict,
    ) -> None:
        """Log audit entry for review actions."""
        import json
        db = await get_db()

        # Get session_id from captura
        async with db.execute(
            "SELECT sesion_id FROM captura WHERE id = ?",
            (captura_id,),
        ) as cursor:
            row = await cursor.fetchone()
            sesion_id = row["sesion_id"] if row else 0

        db = await get_db()
        await db.execute(
            """INSERT INTO sesion_evento
               (sesion_id, tipo, datos)
               VALUES (?, ?, ?)""",
            (sesion_id, f"ocr_{action}", json.dumps({
                "captura_id": captura_id,
                **details,
                "timestamp": datetime.utcnow().isoformat(),
            })),
        )
        await db.commit()


# Global service instance
_review_service: Optional[ReviewService] = None


def get_review_service() -> ReviewService:
    """Get the review service singleton."""
    global _review_service
    if _review_service is None:
        _review_service = ReviewService()
    return _review_service
