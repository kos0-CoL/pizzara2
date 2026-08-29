"""GestoPersonalizado domain model.

Represents custom gesture command mapping — T015.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


# Valid system commands
VALID_COMMANDS = {
    "INICIAR_SESION",
    "PAUSAR_SESION",
    "REANUDAR_SESION",
    "CAPTURAR_MANUAL",
    "FINALIZAR_SESION",
    "ACTIVAR_MODO_X",
}


@dataclass
class GestoPersonalizado:
    """Represents a gesture configured by a teacher.

    Attributes:
        id: Unique identifier
        docente_id: Teacher ID
        nombre_gesto: Gesture name (e.g., "mano_abierta")
        comando_asociado: System command triggered
        descripcion_movimiento: Description of gesture motion
        umbral_deteccion: Detection sensitivity (0.0 to 1.0)
        datos_entrenamiento: Training data reference
        activo: Whether gesture is currently enabled
        created_at: Record creation timestamp
        updated_at: Last update timestamp
    """
    id: Optional[int] = None
    docente_id: int = 0
    nombre_gesto: str = ""
    comando_asociado: str = ""
    descripcion_movimiento: Optional[str] = None
    umbral_deteccion: float = 0.7
    datos_entrenamiento: Optional[str] = None
    activo: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: dict) -> "GestoPersonalizado":
        """Create instance from database row."""
        return cls(
            id=row.get("id"),
            docente_id=row.get("docente_id", 0),
            nombre_gesto=row.get("nombre_gesto", ""),
            comando_asociado=row.get("comando_asociado", ""),
            descripcion_movimiento=row.get("descripcion_movimiento"),
            umbral_deteccion=row.get("umbral_deteccion", 0.7),
            datos_entrenamiento=row.get("datos_entrenamiento"),
            activo=bool(row.get("activo", True)),
            created_at=_parse_datetime(row.get("created_at")),
            updated_at=_parse_datetime(row.get("updated_at")),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for database insertion."""
        return {
            "id": self.id,
            "docente_id": self.docente_id,
            "nombre_gesto": self.nombre_gesto,
            "comando_asociado": self.comando_asociado,
            "descripcion_movimiento": self.descripcion_movimiento,
            "umbral_deteccion": self.umbral_deteccion,
            "datos_entrenamiento": self.datos_entrenamiento,
            "activo": self.activo,
        }

    def validate(self) -> list[str]:
        """Validate model data.

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if not self.nombre_gesto or not self.nombre_gesto.strip():
            errors.append("nombre_gesto is required")
        if self.comando_asociado not in VALID_COMMANDS:
            errors.append(f"comando_asociado must be one of {VALID_COMMANDS}")
        if not 0.1 <= self.umbral_deteccion <= 0.99:
            errors.append("umbral_deteccion must be between 0.1 and 0.99")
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
