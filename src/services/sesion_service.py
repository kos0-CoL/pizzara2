"""SesionService — Session management business logic.

Implements T026: Session service for US1.
"""
from datetime import datetime
from typing import Optional, Sequence

from src.models.database import get_db, get_transaction
from src.models.sesion_clase import SesionClase, SessionState
from src.services.base_repository import BaseRepository
from src.services.session_state_machine import SessionStateMachine, validate_session_state_change
from src.services.error_handling import ErrorCategory, handle_error
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


class SesionRepository(BaseRepository[SesionClase]):
    """Repository for SesionClase entities."""

    def __init__(self) -> None:
        super().__init__(SesionClase, "sesion_clase")

    async def get_active_session(self) -> Optional[SesionClase]:
        """Get the currently active session (activa or pausada)."""
        db = await get_db()
        async with db.execute(
            """SELECT * FROM sesion_clase
               WHERE estado IN ('activa', 'pausada')
               ORDER BY fecha_inicio DESC LIMIT 1"""
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return SesionClase.from_row(dict(row))
            return None

    async def get_by_state(self, estado: SessionState) -> Sequence[SesionClase]:
        """Get all sessions with a specific state."""
        db = await get_db()
        async with db.execute(
            "SELECT * FROM sesion_clase WHERE estado = ? ORDER BY fecha_inicio DESC",
            (estado.value,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [SesionClase.from_row(dict(row)) for row in rows]

    async def get_by_docente(
        self,
        docente_id: int,
        limit: int = 50,
    ) -> Sequence[SesionClase]:
        """Get sessions for a specific teacher."""
        db = await get_db()
        async with db.execute(
            """SELECT * FROM sesion_clase
               WHERE docente_id = ?
               ORDER BY fecha_inicio DESC LIMIT ?""",
            (docente_id, limit),
        ) as cursor:
            rows = await cursor.fetchall()
            return [SesionClase.from_row(dict(row)) for row in rows]

    async def get_by_date_range(
        self,
        start: datetime,
        end: datetime,
    ) -> Sequence[SesionClase]:
        """Get sessions within a date range."""
        db = await get_db()
        async with db.execute(
            """SELECT * FROM sesion_clase
               WHERE fecha_inicio BETWEEN ? AND ?
               ORDER BY fecha_inicio DESC""",
            (start.isoformat(), end.isoformat()),
        ) as cursor:
            rows = await cursor.fetchall()
            return [SesionClase.from_row(dict(row)) for row in rows]


class SesionService:
    """Service for session management operations.

    Handles session lifecycle: create, start, pause, resume, end.
    """

    def __init__(self) -> None:
        self._repo = SesionRepository()

    async def create_session(
        self,
        docente_id: Optional[int] = None,
        nombre_docente: Optional[str] = None,
    ) -> SesionClase:
        """Create a new session in 'inactiva' state.

        Args:
            docente_id: Optional teacher ID
            nombre_docente: Optional teacher name (for logging)

        Returns:
            Newly created session
        """
        session = SesionClase(
            fecha_inicio=datetime.utcnow(),
            docente_id=docente_id,
            estado=SessionState.INACTIVA,
        )

        async with get_transaction() as conn:
            cursor = await conn.execute(
                """INSERT INTO sesion_clase
                   (fecha_inicio, docente_id, estado)
                   VALUES (?, ?, ?)""",
                (session.fecha_inicio, session.docente_id, session.estado.value),
            )
            await conn.commit()
            session.id = cursor.lastrowid

        logger.info(
            f"Session created: {session.id} "
            f"(docente: {nombre_docente or docente_id})"
        )

        # Log event
        await self._log_event(session.id, "creada", {"docente": nombre_docente})

        return session

    async def start_session(self, session_id: int) -> SesionClase:
        """Start an inactive session (transition to 'activa').

        Args:
            session_id: Session ID to start

        Returns:
            Updated session

        Raises:
            ValueError: If session not found or invalid transition
        """
        session = await self._repo.get_by_id(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        if not validate_session_state_change(session.estado, SessionState.ACTIVA):
            raise ValueError(
                f"Cannot start session in state {session.estado.value}"
            )

        session.estado = SessionState.ACTIVA
        session.fecha_inicio = datetime.utcnow()

        await self._repo.update(session_id, {
            "estado": session.estado.value,
            "fecha_inicio": session.fecha_inicio,
            "updated_at": datetime.utcnow(),
        })

        logger.info(f"Session started: {session_id}")

        await self._log_event(session_id, "iniciada", {
            "timestamp": session.fecha_inicio.isoformat(),
        })

        return session

    async def pause_session(self, session_id: int) -> SesionClase:
        """Pause an active session (transition to 'pausada').

        Args:
            session_id: Session ID to pause

        Returns:
            Updated session

        Raises:
            ValueError: If session not found or invalid transition
        """
        session = await self._repo.get_by_id(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        if not validate_session_state_change(session.estado, SessionState.PAUSADA):
            raise ValueError(
                f"Cannot pause session in state {session.estado.value}"
            )

        old_state = session.estado
        session.estado = SessionState.PAUSADA

        await self._repo.update(session_id, {
            "estado": session.estado.value,
            "updated_at": datetime.utcnow(),
        })

        logger.info(f"Session paused: {session_id}")

        await self._log_event(session_id, "pausada", {
            "from_state": old_state.value,
        })

        return session

    async def resume_session(self, session_id: int) -> SesionClase:
        """Resume a paused session (transition back to 'activa').

        Args:
            session_id: Session ID to resume

        Returns:
            Updated session

        Raises:
            ValueError: If session not found or invalid transition
        """
        session = await self._repo.get_by_id(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        if not validate_session_state_change(session.estado, SessionState.ACTIVA):
            raise ValueError(
                f"Cannot resume session in state {session.estado.value}"
            )

        old_state = session.estado
        session.estado = SessionState.ACTIVA

        await self._repo.update(session_id, {
            "estado": session.estado.value,
            "updated_at": datetime.utcnow(),
        })

        logger.info(f"Session resumed: {session_id}")

        await self._log_event(session_id, "reanudada", {
            "from_state": old_state.value,
        })

        return session

    async def end_session(self, session_id: int) -> SesionClase:
        """End a session (transition to 'finalizada').

        Args:
            session_id: Session ID to end

        Returns:
            Updated session

        Raises:
            ValueError: If session not found or invalid transition
        """
        session = await self._repo.get_by_id(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        if not validate_session_state_change(session.estado, SessionState.FINALIZADA):
            raise ValueError(
                f"Cannot end session in state {session.estado.value}"
            )

        session.estado = SessionState.FINALIZADA
        session.fecha_fin = datetime.utcnow()
        session.calculate_duration()

        await self._repo.update(session_id, {
            "estado": session.estado.value,
            "fecha_fin": session.fecha_fin,
            "duracion_segundos": session.duracion_segundos,
            "updated_at": datetime.utcnow(),
        })

        logger.info(f"Session ended: {session_id} (duration: {session.duracion_segundos}s)")

        await self._log_event(session_id, "finalizada", {
            "duration_seconds": session.duracion_segundos,
        })

        return session

    async def get_session(self, session_id: int) -> Optional[SesionClase]:
        """Get session by ID."""
        return await self._repo.get_by_id(session_id)

    async def get_active_session(self) -> Optional[SesionClase]:
        """Get the currently active session."""
        return await self._repo.get_active_session()

    async def get_session_timeline(
        self,
        session_id: int,
    ) -> list[dict]:
        """Get timeline of events for a session."""
        db = await get_db()
        async with db.execute(
            """SELECT * FROM sesion_evento
               WHERE sesion_id = ?
               ORDER BY timestamp ASC""",
            (session_id,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def _log_event(
        self,
        session_id: int,
        tipo: str,
        datos: Optional[dict] = None,
    ) -> None:
        """Log a session event for audit trail."""
        import json

        db = await get_db()
        await db.execute(
            """INSERT INTO sesion_evento
               (sesion_id, tipo, timestamp, datos)
               VALUES (?, ?, ?, ?)""",
            (session_id, tipo, datetime.utcnow(), json.dumps(datos) if datos else None),
        )
        await db.commit()


# Global service instance
_sesion_service: Optional[SesionService] = None


def get_sesion_service() -> SesionService:
    """Get the session service singleton."""
    global _sesion_service
    if _sesion_service is None:
        _sesion_service = SesionService()
    return _sesion_service
