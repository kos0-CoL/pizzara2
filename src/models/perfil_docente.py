"""PerfilDocente domain model.

Represents teacher profile — T014.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class PerfilDocente:
    """Represents a teacher's identity and preferences.

    Attributes:
        id: Unique identifier
        nombre: Teacher's display name
        registro_activo: Whether facial recognition is active
        umbral_reconocimiento: Recognition threshold (0.0 to 1.0)
        ultimo_registro: Last time facial model was updated
        created_at: Record creation timestamp
        updated_at: Last update timestamp
    """
    id: Optional[int] = None
    nombre: str = ""
    registro_activo: bool = True
    umbral_reconocimiento: float = 0.6
    ultimo_registro: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: dict) -> "PerfilDocente":
        """Create instance from database row."""
        return cls(
            id=row.get("id"),
            nombre=row.get("nombre", ""),
            registro_activo=bool(row.get("registro_activo", True)),
            umbral_reconocimiento=row.get("umbral_reconocimiento", 0.6),
            ultimo_registro=_parse_datetime(row.get("ultimo_registro")),
            created_at=_parse_datetime(row.get("created_at")),
            updated_at=_parse_datetime(row.get("updated_at")),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for database insertion."""
        return {
            "id": self.id,
            "nombre": self.nombre,
            "registro_activo": self.registro_activo,
            "umbral_reconocimiento": self.umbral_reconocimiento,
            "ultimo_registro": self.ultimo_registro,
        }

    def validate(self) -> list[str]:
        """Validate model data.

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if not self.nombre or not self.nombre.strip():
            errors.append("nombre is required and cannot be empty")
        if not 0.1 <= self.umbral_reconocimiento <= 0.99:
            errors.append("umbral_reconocimiento must be between 0.1 and 0.99")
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
