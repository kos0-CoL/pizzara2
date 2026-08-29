"""ConocimientoCompartido domain model.

Represents shared knowledge resources — T017.
"""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class ResourceType(Enum):
    """Types of shared knowledge resources."""
    GESTO = "gesto"
    CONFIGURACION = "configuracion"
    MODELO_FACIAL = "modelo_facial"
    MODELO_OCR = "modelo_ocr"


@dataclass
class ConocimientoCompartido:
    """Represents a shared knowledge resource.

    Attributes:
        id: Unique identifier
        tipo_recurso: Type of resource
        origen_docente_id: Teacher who contributed
        nombre: Human-readable name
        descripcion: Detailed description
        datos_recurso: Resource data reference
        licencia_uso: Usage license
        validado_por: Comma-separated teacher IDs who validated
        fecha_contribucion: When contributed
        fecha_validacion: Last validation timestamp
        usos_count: Number of times used
        activo: Whether resource is available
    """
    id: Optional[int] = None
    tipo_recurso: ResourceType = ResourceType.GESTO
    origen_docente_id: int = 0
    nombre: str = ""
    descripcion: Optional[str] = None
    datos_recurso: str = ""
    licencia_uso: str = "cc_by_sa"
    validado_por: Optional[str] = None
    fecha_contribucion: Optional[datetime] = None
    fecha_validacion: Optional[datetime] = None
    usos_count: int = 0
    activo: bool = True
    privacidad: str = "institution"  # private, institution, public

    @classmethod
    def from_row(cls, row: dict) -> "ConocimientoCompartido":
        """Create instance from database row."""
        return cls(
            id=row.get("id"),
            tipo_recurso=ResourceType(row.get("tipo_recurso", "gesto")),
            origen_docente_id=row.get("origen_docente_id", 0),
            nombre=row.get("nombre", ""),
            descripcion=row.get("descripcion"),
            datos_recurso=row.get("datos_recurso", ""),
            licencia_uso=row.get("licencia_uso", "cc_by_sa"),
            validado_por=row.get("validado_por"),
            fecha_contribucion=_parse_datetime(row.get("fecha_contribucion")),
            fecha_validacion=_parse_datetime(row.get("fecha_validacion")),
            usos_count=row.get("usos_count", 0),
            activo=bool(row.get("activo", True)),
            privacidad=row.get("privacidad", "institution"),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for database insertion."""
        return {
            "id": self.id,
            "tipo_recurso": self.tipo_recurso.value,
            "origen_docente_id": self.origen_docente_id,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "datos_recurso": self.datos_recurso,
            "licencia_uso": self.licencia_uso,
            "validado_por": self.validado_por,
            "fecha_validacion": self.fecha_validacion,
            "usos_count": self.usos_count,
            "activo": self.activo,
            "privacidad": self.privacidad,
        }

    def add_validator(self, teacher_id: int) -> None:
        """Add a validator to the resource."""
        if self.validado_por:
            validators = set(self.validado_por.split(","))
            validators.add(str(teacher_id))
            self.validado_por = ",".join(sorted(validators))
        else:
            self.validado_por = str(teacher_id)

    def get_validator_ids(self) -> list[int]:
        """Get list of validator teacher IDs."""
        if not self.validado_por:
            return []
        return [int(x) for x in self.validado_por.split(",") if x]


def _parse_datetime(value) -> Optional[datetime]:
    """Parse datetime from various formats."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value
