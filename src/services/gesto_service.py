"""Gesture service for teacher gesture management.

Implements T059: GestoPersonalizado service for US5.
Implements T061: Command-to-gesture mapping.
Implements T063: Gesture training workflow.
Implements Principio 5: fallback to conventional interface.
"""
from typing import Optional, Sequence

from src.models.database import get_db, get_transaction
from src.models.gesto_personalizado import GestoPersonalizado, VALID_COMMANDS
from src.services.base_repository import BaseRepository
from src.services.gesture_recognition_service import get_gesture_recognition_service
from src.services.command_dispatcher import get_dispatcher, CommandType
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


class GestoRepository(BaseRepository[GestoPersonalizado]):
    """Repository for GestoPersonalizado entities."""

    def __init__(self) -> None:
        super().__init__(GestoPersonalizado, "gesto_personalizado")

    async def get_by_docente(self, docente_id: int) -> Sequence[GestoPersonalizado]:
        """Get all gestures for a teacher."""
        db = await get_db()
        async with db.execute(
            "SELECT * FROM gesto_personalizado WHERE docente_id = ? ORDER BY comando_asociado",
            (docente_id,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [GestoPersonalizado.from_row(dict(row)) for row in rows]

    async def get_active_by_command(
        self,
        docente_id: int,
        comando: str,
    ) -> Optional[GestoPersonalizado]:
        """Get active gesture for a command."""
        db = await get_db()
        async with db.execute(
            """SELECT * FROM gesto_personalizado
               WHERE docente_id = ? AND comando_asociado = ? AND activo = 1
               LIMIT 1""",
            (docente_id, comando),
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return GestoPersonalizado.from_row(dict(row))
            return None

    async def get_active_gestures(
        self,
        docente_id: int,
    ) -> Sequence[GestoPersonalizado]:
        """Get all active gestures for a teacher."""
        db = await get_db()
        async with db.execute(
            """SELECT * FROM gesto_personalizado
               WHERE docente_id = ? AND activo = 1
               ORDER BY comando_asociado""",
            (docente_id,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [GestoPersonalizado.from_row(dict(row)) for row in rows]


class GestoService:
    """Service for gesture management.

    Handles gesture registration, training, and command mapping.
    Per Principio 5: all commands available via conventional interface.
    """

    def __init__(self) -> None:
        self._repo = GestoRepository()
        self._gesture_rec = get_gesture_recognition_service()
        self._dispatcher = get_dispatcher()

    async def create_gesture(
        self,
        docente_id: int,
        nombre_gesto: str,
        comando_asociado: str,
        descripcion_movimiento: Optional[str] = None,
        umbral_deteccion: float = 0.7,
    ) -> GestoPersonalizado:
        """Create a new gesture mapping.

        Args:
            docente_id: Teacher ID
            nombre_gesto: Gesture name
            comando_asociado: System command to trigger
            descripcion_movimiento: Human-readable description
            umbral_deteccion: Detection sensitivity

        Returns:
            Created gesture
        """
        if comando_asociado not in VALID_COMMANDS:
            raise ValueError(f"Invalid command: {comando_asociado}")

        # Deactivate existing gesture for this command
        existing = await self._repo.get_active_by_command(docente_id, comando_asociado)
        if existing:
            await self._repo.update(existing.id, {"activo": False})

        gesto = GestoPersonalizado(
            docente_id=docente_id,
            nombre_gesto=nombre_gesto,
            comando_asociado=comando_asociado,
            descripcion_movimiento=descripcion_movimiento,
            umbral_deteccion=umbral_deteccion,
            activo=True,
        )

        async with get_transaction() as conn:
            cursor = await conn.execute(
                """INSERT INTO gesto_personalizado
                   (docente_id, nombre_gesto, comando_asociado,
                    descripcion_movimiento, umbral_deteccion, activo)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    gesto.docente_id,
                    gesto.nombre_gesto,
                    gesto.comando_asociado,
                    gesto.descripcion_movimiento,
                    gesto.umbral_deteccion,
                    gesto.activo,
                ),
            )
            await conn.commit()
            gesto.id = cursor.lastrowid

        logger.info(f"Gesture created: {gesto.nombre_gesto} -> {gesto.comando_asociado}")
        return gesto

    async def get_gesture(self, gesto_id: int) -> Optional[GestoPersonalizado]:
        """Get gesture by ID."""
        return await self._repo.get_by_id(gesto_id)

    async def get_teacher_gestures(
        self,
        docente_id: int,
        active_only: bool = False,
    ) -> Sequence[GestoPersonalizado]:
        """Get gestures for a teacher."""
        if active_only:
            return await self._repo.get_active_gestures(docente_id)
        return await self._repo.get_by_docente(docente_id)

    async def update_gesture(
        self,
        gesto_id: int,
        nombre_gesto: Optional[str] = None,
        comando_asociado: Optional[str] = None,
        descripcion_movimiento: Optional[str] = None,
        umbral_deteccion: Optional[float] = None,
        activo: Optional[bool] = None,
    ) -> GestoPersonalizado:
        """Update gesture configuration."""
        gesto = await self._repo.get_by_id(gesto_id)
        if not gesto:
            raise ValueError(f"Gesture {gesto_id} not found")

        if comando_asociado is not None and comando_asociado not in VALID_COMMANDS:
            raise ValueError(f"Invalid command: {comando_asociado}")

        updates: dict = {}
        if nombre_gesto is not None:
            gesto.nombre_gesto = nombre_gesto
            updates["nombre_gesto"] = nombre_gesto
        if comando_asociado is not None:
            gesto.comando_asociado = comando_asociado
            updates["comando_asociado"] = comando_asociado
        if descripcion_movimiento is not None:
            gesto.descripcion_movimiento = descripcion_movimiento
            updates["descripcion_movimiento"] = descripcion_movimiento
        if umbral_deteccion is not None:
            gesto.umbral_deteccion = umbral_deteccion
            updates["umbral_deteccion"] = umbral_deteccion
        if activo is not None:
            gesto.activo = activo
            updates["activo"] = activo

        if updates:
            await self._repo.update(gesto_id, updates)

        return gesto

    async def delete_gesture(self, gesto_id: int) -> bool:
        """Delete a gesture."""
        gesto = await self._repo.get_by_id(gesto_id)
        if not gesto:
            return False

        # Remove from gesture recognition if available
        if self._gesture_rec.is_available():
            await self._gesture_rec.remove_gesture(gesto.nombre_gesto)

        await self._repo.delete(gesto_id)
        logger.info(f"Gesture deleted: {gesto_id}")
        return True

    async def train_gesture(
        self,
        gesto_id: int,
        training_frames: list[bytes],
    ) -> dict:
        """Train gesture with collected samples.

        Args:
            gesto_id: Gesture ID
            training_frames: List of frame samples

        Returns:
            Training result info
        """
        gesto = await self._repo.get_by_id(gesto_id)
        if not gesto:
            return {"success": False, "error": "Gesture not found"}

        if not self._gesture_rec.is_available():
            return {"success": False, "error": "Gesture recognition not available"}

        if len(training_frames) < 3:
            return {"success": False, "error": "Need at least 3 training samples"}

        # Map command string to CommandType
        try:
            cmd_type = CommandType(gesto.comando_asociado)
        except ValueError:
            return {"success": False, "error": f"Unknown command: {gesto.comando_asociado}"}

        success = await self._gesture_rec.train_gesture(
            gesto.nombre_gesto,
            gesto.comando_asociado,
            training_frames,
        )

        if success:
            gesto.datos_entrenamiento = f"trained_{len(training_frames)}_samples"
            await self._repo.update(gesto_id, {
                "datos_entrenamiento": gesto.datos_entrenamiento
            })
            logger.info(f"Gesture trained: {gesto.nombre_gesto}")

        return {
            "success": success,
            "gesture_id": gesto_id,
            "samples": len(training_frames),
        }

    async def process_gesture_frame(self, frame_data: bytes) -> Optional[dict]:
        """Process frame for gesture recognition.

        Returns gesture match info if detected.
        """
        if not self._gesture_rec.is_available():
            return None

        match = await self._gesture_rec.process_frame(frame_data, 640, 480)
        if not match or not match.detected:
            return None

        return {
            "gesture_name": match.gesture_name,
            "command": match.command,
            "confidence": match.confidence,
        }

    def get_available_commands(self) -> list[str]:
        """Get list of valid system commands."""
        return list(VALID_COMMANDS)


# Global service instance
_gesto_service: Optional[GestoService] = None


def get_gesto_service() -> GestoService:
    """Get the gesture service singleton."""
    global _gesto_service
    if _gesto_service is None:
        _gesto_service = GestoService()
    return _gesto_service
