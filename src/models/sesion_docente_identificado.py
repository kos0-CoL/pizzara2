"""SesionDocenteIdentificado domain model.

Tracks which teacher was identified for a session and how.
Implements T054: Teacher identification during session start for US4.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class SesionDocenteIdentificado:
    """Represents teacher identification association with a session.

    Attributes:
        id: Unique identifier
        sesion_id: Associated session ID
        docente_id: Teacher profile ID
        metodo_identificacion: 'facial' | 'manual'
        timestamp_identificacion: When identification occurred
        created_at: Record creation timestamp
    """
    id: Optional[int] = None
    sesion_id: int = 0
    docente_id: int = 0
    metodo_identificacion: str = "manual"
    timestamp_identificacion: Optional[datetime] = None
    created_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: dict) -> "SesionDocenteIdentificado":
        """Create instance from database row."""
        return cls(
            id=row.get("id"),
            sesion_id=row.get("sesion_id", 0),
            docente_id=row.get("docente_id", 0),
            metodo_identificacion=row.get("metodo_identificacion", "manual"),
            timestamp_identificacion=_parse_datetime(row.get("timestamp_identificacion")),
            created_at=_parse_datetime(row.get("created_at")),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "sesion_id": self.sesion_id,
            "docente_id": self.docente_id,
            "metodo_identificacion": self.metodo_identificacion,
            "timestamp_identificacion": self.timestamp_identificacion,
        }

    def validate(self) -> list[str]:
        """Validate model data."""
        errors = []
        if self.sesion_id <= 0:
            errors.append("sesion_id is required")
        if self.docente_id <= 0:
            errors.append("docente_id is required")
        if self.metodo_identificacion not in ("facial", "manual"):
            errors.append("metodo_identificacion must be 'facial' or 'manual'")
        return errors


def _parse_datetime(value) -> Optional[datetime]:
    """Parse datetime from various formats."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value
