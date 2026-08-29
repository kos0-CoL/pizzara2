"""Report service for session reporting.

Implements T067: ReportService for US6.
Implements T069: Timeline compilation from session events.
Implements T070: OCR content consolidation.
Implements T071: Basic statistics.
Implements T072: Summary generation from OCR results.
Implements Principio 15: no fabricating information.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Sequence

from src.models.database import get_db
from src.models.sesion_clase import SesionClase, SessionState
from src.models.captura import Captura
from src.models.resultado_ocr import ResultadoOCR, ContentClassification
from src.models.perfil_docente import PerfilDocente
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class ReportStatistics:
    """Statistics for a session report."""
    total_capturas: int
    manual_capturas: int
    automatic_capturas: int
    duracion_minutos: float
    captura_rate: float  # captures per minute
    detected_text: int
    uncertain_text: int
    unrecognized_text: int
    correction_count: int


@dataclass
class TimelineEvent:
    """A single event in the session timeline."""
    timestamp: datetime
    event_type: str
    description: str
    details: Optional[dict] = None


@dataclass
class SessionReport:
    """Complete session report."""
    session_id: int
    teacher_name: Optional[str]
    teacher_id: Optional[int]
    fecha_inicio: datetime
    fecha_fin: Optional[datetime]
    duracion_minutos: float
    estado: str
    statistics: ReportStatistics
    timeline: list[TimelineEvent]
    captures: list[dict]
    ocr_results: list[dict]
    consolidated_text: str
    summary: str
    generated_at: datetime

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "session_id": self.session_id,
            "teacher_name": self.teacher_name,
            "teacher_id": self.teacher_id,
            "fecha_inicio": self.fecha_inicio.isoformat() if self.fecha_inicio else None,
            "fecha_fin": self.fecha_fin.isoformat() if self.fecha_fin else None,
            "duracion_minutos": self.duracion_minutos,
            "estado": self.estado,
            "statistics": {
                "total_capturas": self.statistics.total_capturas,
                "manual_capturas": self.statistics.manual_capturas,
                "automatic_capturas": self.statistics.automatic_capturas,
                "duracion_minutos": self.statistics.duracion_minutos,
                "captura_rate": self.statistics.captura_rate,
                "detected_text": self.statistics.detected_text,
                "uncertain_text": self.statistics.uncertain_text,
                "unrecognized_text": self.statistics.unrecognized_text,
                "correction_count": self.statistics.correction_count,
            },
            "timeline": [
                {
                    "timestamp": e.timestamp.isoformat(),
                    "event_type": e.event_type,
                    "description": e.description,
                    "details": e.details,
                }
                for e in self.timeline
            ],
            "captures": self.captures,
            "ocr_results": self.ocr_results,
            "consolidated_text": self.consolidated_text,
            "summary": self.summary,
            "generated_at": self.generated_at.isoformat(),
        }


class ReportService:
    """Service for generating session reports.

    Per Principio 15: no fabricating information.
    Summary is derived from OCR results, not hallucinated.
    """

    async def get_session(self, session_id: int) -> Optional[SesionClase]:
        """Get session by ID."""
        db = await get_db()
        async with db.execute(
            "SELECT * FROM sesion_clase WHERE id = ?",
            (session_id,),
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return SesionClase.from_row(dict(row))
            return None

    async def get_session_captures(self, session_id: int) -> Sequence[Captura]:
        """Get all captures for a session."""
        db = await get_db()
        async with db.execute(
            "SELECT * FROM captura WHERE sesion_id = ? ORDER BY timestamp",
            (session_id,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [Captura.from_row(dict(row)) for row in rows]

    async def get_capture_ocr(self, captura_id: int) -> Optional[ResultadoOCR]:
        """Get OCR result for a capture."""
        db = await get_db()
        async with db.execute(
            "SELECT * FROM resultado_ocr WHERE captura_id = ?",
            (captura_id,),
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return ResultadoOCR.from_row(dict(row))
            return None

    async def get_session_events(self, session_id: int) -> Sequence[dict]:
        """Get all events for a session timeline."""
        db = await get_db()
        async with db.execute(
            "SELECT * FROM sesion_evento WHERE sesion_id = ? ORDER BY timestamp",
            (session_id,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_teacher_name(self, teacher_id: int) -> Optional[str]:
        """Get teacher name by ID."""
        db = await get_db()
        async with db.execute(
            "SELECT nombre FROM perfil_docente WHERE id = ?",
            (teacher_id,),
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return row["nombre"]
            return None

    async def calculate_statistics(
        self,
        session: SesionClase,
        captures: Sequence[Captura],
        ocr_results: list[ResultadoOCR],
    ) -> ReportStatistics:
        """Calculate report statistics."""
        manual_count = sum(1 for c in captures if c.tipo_trigger.value == "manual")
        auto_count = len(captures) - manual_count

        duracion = session.duracion_segundos or 0
        duracion_min = duracion / 60.0

        detected = sum(
            1 for r in ocr_results
            if r.clasificacion == ContentClassification.DETECTADO
        )
        uncertain = sum(
            1 for r in ocr_results
            if r.clasificacion == ContentClassification.INCIERTO
        )
        unrecognized = sum(
            1 for r in ocr_results
            if r.clasificacion == ContentClassification.NO_RECONOCIDO
        )
        corrections = sum(1 for r in ocr_results if r.correccion_texto)

        capture_rate = len(captures) / duracion_min if duracion_min > 0 else 0.0

        return ReportStatistics(
            total_capturas=len(captures),
            manual_capturas=manual_count,
            automatic_capturas=auto_count,
            duracion_minutos=round(duracion_min, 1),
            captura_rate=round(capture_rate, 2),
            detected_text=detected,
            uncertain_text=uncertain,
            unrecognized_text=unrecognized,
            correction_count=corrections,
        )

    async def build_timeline(self, events: Sequence[dict]) -> list[TimelineEvent]:
        """Build timeline from session events."""
        timeline = []
        for event in events:
            timeline.append(TimelineEvent(
                timestamp=event.get("timestamp", datetime.utcnow()),
                event_type=event.get("tipo", "unknown"),
                description=self._describe_event(event),
                details=event.get("datos"),
            ))
        return timeline

    def _describe_event(self, event: dict) -> str:
        """Generate human-readable description for an event."""
        tipo = event.get("tipo", "")
        descriptions = {
            "sesion_creada": "Sesión creada",
            "sesion_iniciada": "Sesión iniciada",
            "sesion_pausada": "Sesión pausada",
            "sesion_reanudada": "Sesión reanudada",
            "sesion_finalizada": "Sesión finalizada",
            "captura_manual": "Captura manual",
            "captura_automatica": "Captura automática",
            "ocr_procesado": "OCR procesado",
        }
        return descriptions.get(tipo, tipo.replace("_", " ").capitalize())

    async def consolidate_ocr_text(
        self,
        ocr_results: list[ResultadoOCR],
    ) -> str:
        """Consolidate text from all OCR results.

        Per Principio 15: uses corrected text when available.
        """
        texts = []
        for result in ocr_results:
            effective = result.get_effective_text()
            if effective and effective.strip():
                texts.append(effective.strip())
        return "\n\n".join(texts)

    async def generate_summary(
        self,
        ocr_results: list[ResultadoOCR],
        statistics: ReportStatistics,
    ) -> str:
        """Generate summary from OCR results.

        Per Principio 15: no fabricating information.
        Summary is derived from actual OCR content, not hallucinated.
        """
        if not ocr_results:
            return "No se realizó procesamiento OCR en esta sesión."

        detected_count = statistics.detected_text
        uncertain_count = statistics.uncertain_text
        unrecognized_count = statistics.unrecognized_text
        correction_count = statistics.correction_count

        total = len(ocr_results)
        detected_pct = (detected_count / total * 100) if total > 0 else 0

        summary_parts = [
            f"Se realizaron {statistics.total_capturas} capturas durante la sesión.",
        ]

        if detected_count > 0:
            summary_parts.append(
                f"{detected_count} capturas con texto claramente detectado ({detected_pct:.0f}%)."
            )

        if uncertain_count > 0:
            summary_parts.append(
                f"{uncertain_count} capturas con texto incierto que requiere revisión."
            )

        if unrecognized_count > 0:
            summary_parts.append(
                f"{unrecognized_count} capturas donde no se reconoció texto con certeza."
            )

        if correction_count > 0:
            summary_parts.append(
                f"Se aplicaron {correction_count} correcciones manuales al contenido."
            )

        return " ".join(summary_parts)

    async def generate_report(self, session_id: int) -> Optional[SessionReport]:
        """Generate complete session report.

        Args:
            session_id: Session to report on

        Returns:
            SessionReport or None if session not found
        """
        session = await self.get_session(session_id)
        if not session:
            logger.warning(f"Session {session_id} not found for report")
            return None

        # Gather data
        captures = await self.get_session_captures(session_id)
        events = await self.get_session_events(session_id)

        ocr_results = []
        for capture in captures:
            ocr = await self.get_capture_ocr(capture.id)
            if ocr:
                ocr_results.append(ocr)

        # Get teacher info
        teacher_name = None
        if session.docente_id:
            teacher_name = await self.get_teacher_name(session.docente_id)

        # Build report components
        statistics = await self.calculate_statistics(session, captures, ocr_results)
        timeline = await self.build_timeline(events)
        consolidated_text = await self.consolidate_ocr_text(ocr_results)
        summary = await self.generate_summary(ocr_results, statistics)

        # Build capture list
        capture_list = [
            {
                "id": c.id,
                "timestamp": c.timestamp.isoformat() if c.timestamp else None,
                "tipo": c.tipo_trigger.value,
                "width": c.ancho_px,
                "height": c.alto_px,
                "path": c.ruta_imagen_original,
                "has_ocr": any(r.captura_id == c.id for r in ocr_results),
            }
            for c in captures
        ]

        # Build OCR results list
        ocr_list = [
            {
                "id": r.id,
                "captura_id": r.captura_id,
                "text": r.get_effective_text()[:200] + "..." if len(r.get_effective_text()) > 200 else r.get_effective_text(),
                "confidence": r.confianza_general,
                "classification": r.clasificacion.value,
                "corrected": bool(r.correccion_texto),
            }
            for r in ocr_results
        ]

        duracion_min = (session.duracion_segundos or 0) / 60.0

        return SessionReport(
            session_id=session.id,
            teacher_name=teacher_name,
            teacher_id=session.docente_id,
            fecha_inicio=session.fecha_inicio,
            fecha_fin=session.fecha_fin,
            duracion_minutos=round(duracion_min, 1),
            estado=session.estado.value,
            statistics=statistics,
            timeline=timeline,
            captures=capture_list,
            ocr_results=ocr_list,
            consolidated_text=consolidated_text,
            summary=summary,
            generated_at=datetime.utcnow(),
        )


# Global service instance
_report_service: Optional[ReportService] = None


def get_report_service() -> ReportService:
    """Get the report service singleton."""
    global _report_service
    if _report_service is None:
        _report_service = ReportService()
    return _report_service
