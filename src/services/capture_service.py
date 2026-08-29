"""CaptureService — Capture management business logic.

Implements T032: Capture service for US2.
Implements T036: Processed image generation.
Implements Principio 12: preserve original images without destructive modifications.
"""
from datetime import datetime
from pathlib import Path
from typing import Optional, Sequence

from src.models.database import get_db, get_transaction
from src.models.captura import Captura, TriggerType
from src.services.base_repository import BaseRepository
from src.services.storage_service import get_storage_service
from src.services.sesion_service import get_sesion_service
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


class CapturaRepository(BaseRepository[Captura]):
    """Repository for Captura entities."""

    def __init__(self) -> None:
        super().__init__(Captura, "captura")

    async def get_by_session(
        self,
        sesion_id: int,
        limit: int = 500,
    ) -> Sequence[Captura]:
        """Get all captures for a session."""
        db = await get_db()
        async with db.execute(
            """SELECT * FROM captura
               WHERE sesion_id = ?
               ORDER BY timestamp DESC LIMIT ?""",
            (sesion_id, limit),
        ) as cursor:
            rows = await cursor.fetchall()
            return [Captura.from_row(dict(row)) for row in rows]

    async def get_by_trigger_type(
        self,
        sesion_id: int,
        trigger_type: TriggerType,
    ) -> Sequence[Captura]:
        """Get captures by trigger type."""
        db = await get_db()
        async with db.execute(
            """SELECT * FROM captura
               WHERE sesion_id = ? AND tipo_trigger = ?
               ORDER BY timestamp DESC""",
            (sesion_id, trigger_type.value),
        ) as cursor:
            rows = await cursor.fetchall()
            return [Captura.from_row(dict(row)) for row in rows]

    async def get_count_by_session(self, sesion_id: int) -> int:
        """Get capture count for a session."""
        db = await get_db()
        async with db.execute(
            "SELECT COUNT(*) as count FROM captura WHERE sesion_id = ?",
            (sesion_id,),
        ) as cursor:
            row = await cursor.fetchone()
            return row["count"] if row else 0


class CaptureService:
    """Service for capture operations.

    Handles manual and automatic capture of whiteboard content.
    Implements Principio 12: original images are preserved without modification.
    """

    def __init__(self) -> None:
        self._repo = CapturaRepository()
        self._storage = get_storage_service()
        self._sesion_service = get_sesion_service()

    async def create_capture(
        self,
        sesion_id: int,
        image_data: bytes,
        trigger_type: TriggerType = TriggerType.MANUAL,
        deteccion_cambio: bool = False,
        width: int = 0,
        height: int = 0,
    ) -> Captura:
        """Create a new capture.

        Args:
            sesion_id: Session ID to associate with
            image_data: Raw image bytes
            trigger_type: How capture was triggered
            deteccion_cambio: Whether automatic detection triggered this
            width: Image width in pixels
            height: Image height in pixels

        Returns:
            Created capture record
        """
        timestamp = datetime.utcnow()

        # Save original image (Principio 12: preserve without modification)
        original_path = self._storage.save_image(
            session_id=sesion_id,
            image_data=image_data,
            trigger_type=trigger_type.value,
            timestamp=timestamp,
            suffix="original",
        )

        # Create capture record
        captura = Captura(
            sesion_id=sesion_id,
            timestamp=timestamp,
            ruta_imagen_original=str(original_path),
            ancho_px=width,
            alto_px=height,
            tipo_trigger=trigger_type,
            deteccion_cambio=deteccion_cambio,
        )

        async with get_transaction() as conn:
            cursor = await conn.execute(
                """INSERT INTO captura
                   (sesion_id, timestamp, ruta_imagen_original,
                    ancho_px, alto_px, tipo_trigger, deteccion_cambio)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    captura.sesion_id,
                    captura.timestamp,
                    captura.ruta_imagen_original,
                    captura.ancho_px,
                    captura.alto_px,
                    captura.tipo_trigger.value,
                    captura.deteccion_cambio,
                ),
            )
            await conn.commit()
            captura.id = cursor.lastrowid

        logger.info(
            f"Capture created: {captura.id} "
            f"(session: {sesion_id}, trigger: {trigger_type.value})"
        )

        return captura

    async def create_processed_version(
        self,
        captura_id: int,
        processed_data: bytes,
    ) -> Captura:
        """Create a processed version of an existing capture.

        The original image is never modified.

        Args:
            captura_id: Original capture ID
            processed_data: Processed image bytes

        Returns:
            Updated capture with processed image path
        """
        captura = await self._repo.get_by_id(captura_id)
        if not captura:
            raise ValueError(f"Capture {captura_id} not found")

        # Save processed image (different from original)
        processed_path = self._storage.save_image(
            session_id=captura.sesion_id,
            image_data=processed_data,
            trigger_type=captura.tipo_trigger.value,
            timestamp=captura.timestamp,
            suffix="processed",
        )

        captura.ruta_imagen_procesada = str(processed_path)

        await self._repo.update(captura_id, {
            "ruta_imagen_procesada": captura.ruta_imagen_procesada,
        })

        logger.debug(f"Processed version created: {processed_path}")

        return captura

    async def get_capture(self, capture_id: int) -> Optional[Captura]:
        """Get capture by ID."""
        return await self._repo.get_by_id(capture_id)

    async def get_session_captures(
        self,
        sesion_id: int,
        limit: int = 500,
    ) -> Sequence[Captura]:
        """Get all captures for a session."""
        return await self._repo.get_by_session(sesion_id, limit)

    async def get_capture_count(self, sesion_id: int) -> int:
        """Get capture count for a session."""
        return await self._repo.get_count_by_session(sesion_id)

    async def validate_session_active(self, sesion_id: int) -> bool:
        """Validate that a session is active and can receive captures.

        Args:
            sesion_id: Session ID to validate

        Returns:
            True if session is active (activa or pausada)
        """
        from src.models.sesion_clase import SessionState

        session = await self._sesion_service.get_session(sesion_id)
        if not session:
            return False

        return session.estado in (SessionState.ACTIVA, SessionState.PAUSADA)

    async def associate_capture_with_session(
        self,
        capture_id: int,
        sesion_id: int,
    ) -> Captura:
        """Re-associate a capture with a different session.

        Args:
            capture_id: Capture to re-associate
            sesion_id: New session ID

        Returns:
            Updated capture
        """
        captura = await self._repo.get_by_id(capture_id)
        if not captura:
            raise ValueError(f"Capture {capture_id} not found")

        old_sesion = captura.sesion_id
        captura.sesion_id = sesion_id

        await self._repo.update(capture_id, {"sesion_id": sesion_id})

        logger.info(f"Capture {capture_id} re-associated: {old_sesion} -> {sesion_id}")

        return captura


# Global service instance
_capture_service: Optional[CaptureService] = None


def get_capture_service() -> CaptureService:
    """Get the capture service singleton."""
    global _capture_service
    if _capture_service is None:
        _capture_service = CaptureService()
    return _capture_service
