"""PreferenciaDocente domain model.

Represents teacher preferences — T016.
"""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class PreferenceType(Enum):
    """Valid preference data types."""
    BOOLEANO = "booleano"
    ENTERO = "entero"
    REAL = "real"
    TEXTO = "texto"
    OPCION = "opcion"


@dataclass
class PreferenciaDocente:
    """Represents configurable teacher preference.

    Attributes:
        id: Unique identifier
        docente_id: Teacher ID
        clave: Preference key
        valor: Preference value (string representation)
        tipo_dato: Data type
        descripcion: Human-readable description
        created_at: Record creation timestamp
        updated_at: Last update timestamp
    """
    id: Optional[int] = None
    docente_id: int = 0
    clave: str = ""
    valor: str = ""
    tipo_dato: PreferenceType = PreferenceType.TEXTO
    descripcion: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: dict) -> "PreferenciaDocente":
        """Create instance from database row."""
        return cls(
            id=row.get("id"),
            docente_id=row.get("docente_id", 0),
            clave=row.get("clave", ""),
            valor=row.get("valor", ""),
            tipo_dato=PreferenceType(row.get("tipo_dato", "texto")),
            descripcion=row.get("descripcion"),
            created_at=_parse_datetime(row.get("created_at")),
            updated_at=_parse_datetime(row.get("updated_at")),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for database insertion."""
        return {
            "id": self.id,
            "docente_id": self.docente_id,
            "clave": self.clave,
            "valor": self.valor,
            "tipo_dato": self.tipo_dato.value,
            "descripcion": self.descripcion,
        }

    def get_typed_value(self) -> any:
        """Get value cast to appropriate Python type."""
        converters = {
            PreferenceType.BOOLEANO: lambda v: v.lower() in ("true", "1", "yes"),
            PreferenceType.ENTERO: int,
            PreferenceType.REAL: float,
            PreferenceType.TEXTO: str,
            PreferenceType.OPCION: str,
        }
        return converters[self.tipo_dato](self.valor)


def _parse_datetime(value) -> Optional[datetime]:
    """Parse datetime from various formats."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value
