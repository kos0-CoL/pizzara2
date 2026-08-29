"""Teacher service for identity management.

Implements T053: Teacher registration workflow with guided capture.
Implements T054: Teacher identification during session start.
Implements T056: Manual teacher identification fallback.
Implements Principio 14: system works without facial recognition.
"""
from datetime import datetime
from typing import Optional, Sequence

from src.models.database import get_db, get_transaction
from src.models.perfil_docente import PerfilDocente
from src.services.base_repository import BaseRepository
from src.services.facial_recognition_service import (
    get_facial_recognition_service,
    RecognitionResult,
)
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


class TeacherRepository(BaseRepository[PerfilDocente]):
    """Repository for PerfilDocente entities."""

    def __init__(self) -> None:
        super().__init__(PerfilDocente, "perfil_docente")

    async def get_by_name(self, nombre: str) -> Optional[PerfilDocente]:
        """Get teacher by exact name."""
        db = await get_db()
        async with db.execute(
            "SELECT * FROM perfil_docente WHERE nombre = ?",
            (nombre,),
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return PerfilDocente.from_row(dict(row))
            return None

    async def get_all_teachers(self) -> Sequence[PerfilDocente]:
        """Get all registered teachers."""
        db = await get_db()
        async with db.execute(
            "SELECT * FROM perfil_docente ORDER BY nombre"
        ) as cursor:
            rows = await cursor.fetchall()
            return [PerfilDocente.from_row(dict(row)) for row in rows]

    async def get_with_facial_registration(self) -> Sequence[PerfilDocente]:
        """Get teachers with active facial registration."""
        db = await get_db()
        async with db.execute(
            "SELECT * FROM perfil_docente WHERE registro_activo = 1 ORDER BY nombre"
        ) as cursor:
            rows = await cursor.fetchall()
            return [PerfilDocente.from_row(dict(row)) for row in rows]


class TeacherService:
    """Service for teacher identity management.

    Handles teacher registration, identification, and session association.
    Per Principio 14: manual fallback always available.
    """

    def __init__(self) -> None:
        self._repo = TeacherRepository()
        self._facial = get_facial_recognition_service()

    # --- Registration ---

    async def create_teacher(self, nombre: str) -> PerfilDocente:
        """Create a new teacher profile.

        Args:
            nombre: Teacher's display name

        Returns:
            Created teacher profile
        """
        # Check for duplicate name
        existing = await self._repo.get_by_name(nombre)
        if existing:
            raise ValueError(f"Teacher with name '{nombre}' already exists")

        teacher = PerfilDocente(
            nombre=nombre,
            registro_activo=True,
            umbral_reconocimiento=0.6,
        )

        async with get_transaction() as conn:
            cursor = await conn.execute(
                """INSERT INTO perfil_docente
                   (nombre, registro_activo, umbral_reconocimiento)
                   VALUES (?, ?, ?)""",
                (teacher.nombre, teacher.registro_activo, teacher.umbral_reconocimiento),
            )
            await conn.commit()
            teacher.id = cursor.lastrowid

        logger.info(f"Teacher created: {teacher.id} ({teacher.nombre})")
        return teacher

    async def get_teacher(self, teacher_id: int) -> Optional[PerfilDocente]:
        """Get teacher by ID."""
        return await self._repo.get_by_id(teacher_id)

    async def get_all_teachers(self) -> Sequence[PerfilDocente]:
        """Get all registered teachers."""
        return await self._repo.get_all_teachers()

    async def update_teacher(
        self,
        teacher_id: int,
        nombre: Optional[str] = None,
        registro_activo: Optional[bool] = None,
        umbral_reconocimiento: Optional[float] = None,
    ) -> PerfilDocente:
        """Update teacher profile."""
        teacher = await self._repo.get_by_id(teacher_id)
        if not teacher:
            raise ValueError(f"Teacher {teacher_id} not found")

        updates: dict = {}
        if nombre is not None:
            teacher.nombre = nombre
            updates["nombre"] = nombre
        if registro_activo is not None:
            teacher.registro_activo = registro_activo
            updates["registro_activo"] = registro_activo
        if umbral_reconocimiento is not None:
            teacher.umbral_reconocimiento = umbral_reconocimiento
            updates["umbral_reconocimiento"] = umbral_reconocimiento

        if updates:
            updates["updated_at"] = datetime.utcnow()
            await self._repo.update(teacher_id, updates)

        return teacher

    async def delete_teacher(self, teacher_id: int) -> bool:
        """Delete a teacher and their facial data."""
        teacher = await self._repo.get_by_id(teacher_id)
        if not teacher:
            return False

        # Remove from facial recognition
        await self._facial.remove_teacher(teacher_id)

        # Delete from DB
        await self._repo.delete(teacher_id)
        logger.info(f"Teacher deleted: {teacher_id}")
        return True

    # --- Facial Registration ---

    async def start_facial_registration(
        self,
        teacher_id: int,
    ) -> dict:
        """Start guided facial registration.

        Args:
            teacher_id: Teacher profile ID

        Returns:
            Registration status info
        """
        teacher = await self._repo.get_by_id(teacher_id)
        if not teacher:
            raise ValueError(f"Teacher {teacher_id} not found")

        if not self._facial.is_available():
            return {
                "started": False,
                "error": "Facial recognition not available",
                "samples_needed": 0,
            }

        success = await self._facial.register_teacher(teacher_id, teacher.nombre)
        current_samples = self._facial.get_sample_count(teacher_id)

        return {
            "started": success,
            "teacher_id": teacher_id,
            "samples_collected": current_samples,
            "samples_required": 5,  # Minimum recommended
            "available": self._facial.is_available(),
        }

    async def add_facial_sample(
        self,
        teacher_id: int,
        image_data: bytes,
    ) -> dict:
        """Add a face sample during registration.

        Args:
            teacher_id: Teacher profile ID
            image_data: Face image bytes

        Returns:
            Sample status info
        """
        if not self._facial.is_available():
            return {"added": False, "error": "Facial recognition not available"}

        teacher = await self._repo.get_by_id(teacher_id)
        if not teacher:
            return {"added": False, "error": "Teacher not found"}

        added = await self._facial.add_face_sample(teacher_id, image_data)
        current = self._facial.get_sample_count(teacher_id)
        ready = current >= 5  # Minimum threshold

        return {
            "added": added,
            "samples_collected": current,
            "samples_required": 5,
            "ready_for_finalization": ready,
        }

    async def finalize_facial_registration(self, teacher_id: int) -> dict:
        """Finalize facial registration.

        Args:
            teacher_id: Teacher profile ID

        Returns:
            Finalization status
        """
        teacher = await self._repo.get_by_id(teacher_id)
        if not teacher:
            return {"success": False, "error": "Teacher not found"}

        if not self._facial.is_available():
            return {"success": False, "error": "Facial recognition not available"}

        success = await self._facial.finalize_registration(teacher_id)

        if success:
            # Update teacher profile
            await self._repo.update(teacher_id, {
                "registro_activo": True,
                "ultimo_registro": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            })
            logger.info(f"Facial registration finalized for teacher {teacher_id}")

        return {
            "success": success,
            "teacher_id": teacher_id,
            "samples": self._facial.get_sample_count(teacher_id),
        }

    # --- Identification ---

    async def identify_teacher(
        self,
        image_data: bytes,
        threshold: float = 0.6,
    ) -> RecognitionResult:
        """Identify teacher from face image.

        Args:
            image_data: Face image bytes
            threshold: Recognition threshold

        Returns:
            RecognitionResult
        """
        if not self._facial.is_available():
            return RecognitionResult(recognized=False, method="unavailable")

        return await self._facial.identify(image_data, threshold)

    async def manual_identify(
        self,
        session_id: int,
        teacher_id: int,
    ) -> dict:
        """Manually identify teacher for a session (fallback).

        Per Principio 14: manual fallback always available.

        Args:
            session_id: Session to associate with
            teacher_id: Teacher to associate

        Returns:
            Association status
        """
        teacher = await self._repo.get_by_id(teacher_id)
        if not teacher:
            return {"success": False, "error": "Teacher not found"}

        db = await get_db()
        await db.execute(
            """INSERT INTO sesion_docente_identificado
               (sesion_id, docente_id, metodo_identificacion, timestamp_identificacion)
               VALUES (?, ?, ?, ?)""",
            (session_id, teacher_id, "manual", datetime.utcnow()),
        )
        await db.commit()

        logger.info(f"Manual identification: teacher {teacher_id} for session {session_id}")

        return {
            "success": True,
            "teacher_id": teacher_id,
            "teacher_name": teacher.nombre,
            "session_id": session_id,
            "method": "manual",
        }

    async def get_session_teacher(self, session_id: int) -> Optional[dict]:
        """Get teacher associated with a session."""
        db = await get_db()
        async with db.execute(
            """SELECT sdi.*, pd.nombre
               FROM sesion_docente_identificado sdi
               JOIN perfil_docente pd ON sdi.docente_id = pd.id
               WHERE sdi.sesion_id = ?
               ORDER BY sdi.timestamp_identificacion DESC LIMIT 1""",
            (session_id,),
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None


# Global service instance
_teacher_service: Optional[TeacherService] = None


def get_teacher_service() -> TeacherService:
    """Get the teacher service singleton."""
    global _teacher_service
    if _teacher_service is None:
        _teacher_service = TeacherService()
    return _teacher_service
