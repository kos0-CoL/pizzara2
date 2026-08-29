"""ElementoGrafico domain model.

Represents non-text visual elements — T018.
"""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional
import json


class GraphicType(Enum):
    """Types of graphic elements."""
    LINEA = "linea"
    FLECHA = "flecha"
    CUADRO = "cuadro"
    CIRCULO = "circulo"
    DIAGRAMA = "diagrama"


@dataclass
class ElementoGrafico:
    """Represents a non-text visual element.

    Attributes:
        id: Unique identifier
        captura_id: Associated capture ID
        tipo: Type of graphic element
        coordenadas: Position/size data (JSON)
        confianza: Detection confidence (0.0 to 1.0)
        etiqueta: Optional label or description
        created_at: Record creation timestamp
    """
    id: Optional[int] = None
    captura_id: int = 0
    tipo: GraphicType = GraphicType.LINEA
    coordenadas: dict = None  # type: ignore
    confianza: float = 0.0
    etiqueta: Optional[str] = None
    created_at: Optional[datetime] = None

    def __post_init__(self) -> None:
        if self.coordenadas is None:
            self.coordenadas = {}

    @classmethod
    def from_row(cls, row: dict) -> "ElementoGrafico":
        """Create instance from database row."""
        coords = row.get("coordenadas", "{}")
        if isinstance(coords, str):
            try:
                coords = json.loads(coords)
            except json.JSONDecodeError:
                coords = {}

        return cls(
            id=row.get("id"),
            captura_id=row.get("captura_id", 0),
            tipo=GraphicType(row.get("tipo", "linea")),
            coordenadas=coords,
            confianza=row.get("confianza", 0.0),
            etiqueta=row.get("etiqueta"),
            created_at=_parse_datetime(row.get("created_at")),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for database insertion."""
        return {
            "id": self.id,
            "captura_id": self.captura_id,
            "tipo": self.tipo.value,
            "coordenadas": json.dumps(self.coordenadas),
            "confianza": self.confianza,
            "etiqueta": self.etiqueta,
        }

    def validate(self) -> list[str]:
        """Validate model data.

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if not 0.0 <= self.confianza <= 1.0:
            errors.append("confianza must be between 0.0 and 1.0")
        if not isinstance(self.coordenadas, dict):
            errors.append("coordenadas must be a dictionary")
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
