"""Captura domain model.

Represents a whiteboard capture — T012.
"""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional


class TriggerType(Enum):
    """How capture was initiated."""
    MANUAL = "manual"
    AUTOMATICO = "automatico"
    PROGRAMADO = "programado"

    @classmethod
    def from_string(cls, value: str) -> "TriggerType":
        """Parse from string value."""
        return cls(value)


@dataclass
class Captura:
    """Represents a whiteboard capture.

    Attributes:
        id: Unique identifier
        sesion_id: Associated session ID
        timestamp: When capture was taken
        ruta_imagen_original: Path to original image
        ruta_imagen_procesada: Path to processed image (optional)
        ancho_px: Image width in pixels
        alto_px: Image height in pixels
        tipo_trigger: How capture was initiated
        deteccion_cambio: Whether automatic trigger detected change
        created_at: Record creation timestamp
    """
    id: Optional[int] = None
    sesion_id: int = 0
    timestamp: Optional[datetime] = None
    ruta_imagen_original: str = ""
    ruta_imagen_procesada: Optional[str] = None
    ancho_px: int = 0
    alto_px: int = 0
    tipo_trigger: TriggerType = TriggerType.MANUAL
    deteccion_cambio: bool = False
    created_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: dict) -> "Captura":
        """Create instance from database row."""
        return cls(
            id=row.get("id"),
            sesion_id=row.get("sesion_id", 0),
            timestamp=_parse_datetime(row.get("timestamp")),
            ruta_imagen_original=row.get("ruta_imagen_original", ""),
            ruta_imagen_procesada=row.get("ruta_imagen_procesada"),
            ancho_px=row.get("ancho_px", 0),
            alto_px=row.get("alto_px", 0),
            tipo_trigger=TriggerType(row.get("tipo_trigger", "manual")),
            deteccion_cambio=bool(row.get("deteccion_cambio", False)),
            created_at=_parse_datetime(row.get("created_at")),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for database insertion."""
        return {
            "id": self.id,
            "sesion_id": self.sesion_id,
            "timestamp": self.timestamp,
            "ruta_imagen_original": self.ruta_imagen_original,
            "ruta_imagen_procesada": self.ruta_imagen_procesada,
            "ancho_px": self.ancho_px,
            "alto_px": self.alto_px,
            "tipo_trigger": self.tipo_trigger.value,
            "deteccion_cambio": self.deteccion_cambio,
        }

    def original_path(self) -> Path:
        """Return Path object for original image."""
        return Path(self.ruta_imagen_original)

    def processed_path(self) -> Optional[Path]:
        """Return Path object for processed image if exists."""
        if self.ruta_imagen_procesada:
            return Path(self.ruta_imagen_procesada)
        return None


def _parse_datetime(value) -> Optional[datetime]:
    """Parse datetime from various formats."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value
