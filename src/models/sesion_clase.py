"""SesionClase domain model.

Represents a class session — T011.
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class SessionState(Enum):
    """Valid session states per data model."""
    INACTIVA = "inactiva"
    ACTIVA = "activa"
    PAUSADA = "pausada"
    FINALIZADA = "finalizada"

    @classmethod
    def valid_transitions(cls) -> dict["SessionState", list["SessionState"]]:
        """Return valid state transitions."""
        return {
            cls.INACTIVA: [cls.ACTIVA],
            cls.ACTIVA: [cls.PAUSADA, cls.FINALIZADA],
            cls.PAUSADA: [cls.ACTIVA, cls.FINALIZADA],
            cls.FINALIZADA: [],  # Terminal state
        }

    def can_transition_to(self, target: "SessionState") -> bool:
        """Check if transition to target state is valid."""
        return target in self.valid_transitions().get(self, [])


@dataclass
class SesionClase:
    """Represents a class session.

    Attributes:
        id: Unique identifier
        fecha_inicio: Session start timestamp
        fecha_fin: Session end timestamp (None while active)
        duracion_segundos: Calculated duration
        docente_id: Associated teacher ID
        estado: Current session state
        created_at: Record creation timestamp
        updated_at: Last update timestamp
    """
    id: Optional[int] = None
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    duracion_segundos: Optional[int] = None
    docente_id: Optional[int] = None
    estado: SessionState = SessionState.INACTIVA
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: dict) -> "SesionClase":
        """Create instance from database row."""
        return cls(
            id=row.get("id"),
            fecha_inicio=_parse_datetime(row.get("fecha_inicio")),
            fecha_fin=_parse_datetime(row.get("fecha_fin")),
            duracion_segundos=row.get("duracion_segundos"),
            docente_id=row.get("docente_id"),
            estado=SessionState(row.get("estado", "inactiva")),
            created_at=_parse_datetime(row.get("created_at")),
            updated_at=_parse_datetime(row.get("updated_at")),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for database insertion."""
        return {
            "id": self.id,
            "fecha_inicio": self.fecha_inicio,
            "fecha_fin": self.fecha_fin,
            "duracion_segundos": self.duracion_segundos,
            "docente_id": self.docente_id,
            "estado": self.estado.value,
        }

    def calculate_duration(self) -> None:
        """Calculate session duration in seconds."""
        if self.fecha_inicio and self.fecha_fin:
            delta = self.fecha_fin - self.fecha_inicio
            self.duracion_segundos = int(delta.total_seconds())

    def transition_to(self, new_state: SessionState) -> bool:
        """Attempt state transition.

        Returns:
            True if transition was valid and performed
        """
        if self.estado.can_transition_to(new_state):
            self.estado = new_state
            self.updated_at = datetime.utcnow()
            return True
        return False


def _parse_datetime(value) -> Optional[datetime]:
    """Parse datetime from various formats."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value
