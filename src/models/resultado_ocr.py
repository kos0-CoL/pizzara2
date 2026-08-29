"""ResultadoOCR domain model.

Represents OCR processing result — T013.
"""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional
import json


class ContentClassification(Enum):
    """OCR content classification based on confidence."""
    DETECTADO = "detectado"      # High confidence > 0.8
    INCIERTO = "incierto"        # Medium/low confidence 0.4-0.8
    NO_RECONOCIDO = "no_reconocido"  # Very low confidence < 0.4

    @classmethod
    def from_confidence(cls, confidence: float) -> "ContentClassification":
        """Determine classification from confidence score."""
        if confidence >= 0.8:
            return cls.DETECTADO
        elif confidence >= 0.4:
            return cls.INCIERTO
        else:
            return cls.NO_RECONOCIDO


@dataclass
class ResultadoOCR:
    """Represents OCR processing result.

    Attributes:
        id: Unique identifier
        captura_id: Associated capture ID
        texto_reconocido: Recognized text content
        confianza_general: Overall confidence score (0.0 to 1.0)
        idioma: Language used for OCR (ISO 639-1)
        clasificacion: Content classification
        metadatos_ocr: Detailed OCR metadata (JSON)
        correccion_texto: Human correction text
        corregido_por: Who made the correction
        corregido_en: When correction was made
        created_at: Record creation timestamp
    """
    id: Optional[int] = None
    captura_id: int = 0
    texto_reconocido: str = ""
    confianza_general: float = 0.0
    idioma: str = "spa"
    clasificacion: ContentClassification = ContentClassification.DETECTADO
    metadatos_ocr: Optional[dict] = None
    correccion_texto: Optional[str] = None
    corregido_por: Optional[str] = None
    corregido_en: Optional[datetime] = None
    created_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row: dict) -> "ResultadoOCR":
        """Create instance from database row."""
        metadatos = row.get("metadatos_ocr")
        if metadatos and isinstance(metadatos, str):
            try:
                metadatos = json.loads(metadatos)
            except json.JSONDecodeError:
                metadatos = None

        return cls(
            id=row.get("id"),
            captura_id=row.get("captura_id", 0),
            texto_reconocido=row.get("texto_reconocido", ""),
            confianza_general=row.get("confianza_general", 0.0),
            idioma=row.get("idioma", "spa"),
            clasificacion=ContentClassification(row.get("clasificacion", "detectado")),
            metadatos_ocr=metadatos,
            correccion_texto=row.get("correccion_texto"),
            corregido_por=row.get("corregido_por"),
            corregido_en=_parse_datetime(row.get("corregido_en")),
            created_at=_parse_datetime(row.get("created_at")),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for database insertion."""
        return {
            "id": self.id,
            "captura_id": self.captura_id,
            "texto_reconocido": self.texto_reconocido,
            "confianza_general": self.confianza_general,
            "idioma": self.idioma,
            "clasificacion": self.clasificacion.value,
            "metadatos_ocr": json.dumps(self.metadatos_ocr) if self.metadatos_ocr else None,
            "correccion_texto": self.correccion_texto,
            "corregido_por": self.corregido_por,
            "corregido_en": self.corregido_en,
        }

    def get_effective_text(self) -> str:
        """Get text to use — correction if available, else OCR result."""
        return self.correccion_texto or self.texto_reconocido

    def apply_correction(self, corrected_text: str, corrector: str = "teacher") -> None:
        """Apply human correction to OCR result."""
        self.correccion_texto = corrected_text
        self.corregido_por = corrector
        self.corregido_en = datetime.utcnow()


def _parse_datetime(value) -> Optional[datetime]:
    """Parse datetime from various formats."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value
