"""Report templates for session reports.

Implements T068: Report template for US6.
Supports text and markdown output formats.
"""
from typing import Protocol

from src.services.report_service import SessionReport


class ReportFormatter(Protocol):
    """Protocol for report formatters."""

    def format(self, report: SessionReport) -> str:
        """Format report to string."""
        ...


class TextReportFormatter:
    """Plain text report formatter."""

    def format(self, report: SessionReport) -> str:
        """Format report as plain text."""
        lines = []

        lines.append("=" * 60)
        lines.append("INFORME DE SESIÓN")
        lines.append("=" * 60)
        lines.append("")

        lines.append(f"ID Sesión: {report.session_id}")
        lines.append(f"Fecha: {self._format_datetime(report.fecha_inicio)}")
        if report.fecha_fin:
            lines.append(f"Fin: {self._format_datetime(report.fecha_fin)}")
        lines.append(f"Duración: {report.duracion_minutos:.1f} minutos")
        lines.append(f"Estado: {report.estado}")
        if report.teacher_name:
            lines.append(f"Docente: {report.teacher_name}")
        elif report.teacher_id:
            lines.append(f"Docente ID: {report.teacher_id}")
        lines.append("")

        lines.append("-" * 40)
        lines.append("ESTADÍSTICAS")
        lines.append("-" * 40)
        lines.append(f"Total capturas: {report.statistics.total_capturas}")
        lines.append(f"  - Manuales: {report.statistics.manual_capturas}")
        lines.append(f"  - Automáticas: {report.statistics.automatic_capturas}")
        lines.append(f"Tasa de captura: {report.statistics.captura_rate:.2f}/min")
        lines.append("")
        lines.append(f"Texto detectado: {report.statistics.detected_text}")
        lines.append(f"Texto incierto: {report.statistics.uncertain_text}")
        lines.append(f"Sin reconocer: {report.statistics.unrecognized_text}")
        lines.append(f"Correcciones: {report.statistics.correction_count}")
        lines.append("")

        if report.timeline:
            lines.append("-" * 40)
            lines.append("CRONOLOGÍA")
            lines.append("-" * 40)
            for event in report.timeline:
                lines.append(f"[{self._format_datetime(event.timestamp)}] {event.description}")
            lines.append("")

        if report.ocr_results:
            lines.append("-" * 40)
            lines.append("RESULTADOS OCR")
            lines.append("-" * 40)
            for result in report.ocr_results:
                marker = "[CORREGIDO]" if result.get("corrected") else ""
                lines.append(f"Captura #{result['id']} {marker}")
                lines.append(f"  Clasificación: {result['classification']}")
                lines.append(f"  Confianza: {result['confidence']:.0%}")
                lines.append(f"  Texto: {result['text'][:100]}...")
                lines.append("")
            lines.append("")

        if report.consolidated_text:
            lines.append("-" * 40)
            lines.append("CONTENIDO CONSOLIDADO")
            lines.append("-" * 40)
            lines.append(report.consolidated_text)
            lines.append("")

        lines.append("-" * 40)
        lines.append("RESUMEN")
        lines.append("-" * 40)
        lines.append(report.summary)
        lines.append("")
        lines.append(f"Generado: {self._format_datetime(report.generated_at)}")

        return "\n".join(lines)

    def _format_datetime(self, dt) -> str:
        """Format datetime for display."""
        if dt is None:
            return "N/A"
        return dt.strftime("%Y-%m-%d %H:%M:%S")


class MarkdownReportFormatter:
    """Markdown report formatter."""

    def format(self, report: SessionReport) -> str:
        """Format report as Markdown."""
        lines = []

        lines.append(f"# Informe de Sesión #{report.session_id}")
        lines.append("")
        lines.append("## Información General")
        lines.append("")
        lines.append("| Campo | Valor |")
        lines.append("|-------|-------|")
        lines.append(f"| ID Sesión | {report.session_id} |")
        lines.append(f"| Fecha | {self._format_datetime(report.fecha_inicio)} |")
        if report.fecha_fin:
            lines.append(f"| Fin | {self._format_datetime(report.fecha_fin)} |")
        lines.append(f"| Duración | {report.duracion_minutos:.1f} minutos |")
        lines.append(f"| Estado | {report.estado} |")
        if report.teacher_name:
            lines.append(f"| Docente | {report.teacher_name} |")
        elif report.teacher_id:
            lines.append(f"| Docente ID | {report.teacher_id} |")
        lines.append("")

        lines.append("## Estadísticas")
        lines.append("")
        lines.append(f"- **Total capturas**: {report.statistics.total_capturas}")
        lines.append(f"  - Manuales: {report.statistics.manual_capturas}")
        lines.append(f"  - Automáticas: {report.statistics.automatic_capturas}")
        lines.append(f"- **Tasa de captura**: {report.statistics.captura_rate:.2f}/min")
        lines.append(f"- **Texto detectado**: {report.statistics.detected_text}")
        lines.append(f"- **Texto incierto**: {report.statistics.uncertain_text}")
        lines.append(f"- **Sin reconocer**: {report.statistics.unrecognized_text}")
        lines.append(f"- **Correcciones**: {report.statistics.correction_count}")
        lines.append("")

        if report.timeline:
            lines.append("## Cronología")
            lines.append("")
            lines.append("| Hora | Evento |")
            lines.append("|------|--------|")
            for event in report.timeline:
                lines.append(f"| {self._format_datetime(event.timestamp)} | {event.description} |")
            lines.append("")

        if report.ocr_results:
            lines.append("## Resultados OCR")
            lines.append("")
            for result in report.ocr_results:
                marker = "**[CORREGIDO]** " if result.get("corrected") else ""
                lines.append(f"### Captura #{result['id']} {marker}")
                lines.append("")
                lines.append(f"- **Clasificación**: `{result['classification']}`")
                lines.append(f"- **Confianza**: {result['confidence']:.0%}")
                lines.append(f"- **Texto**: {result['text']}")
                lines.append("")

        if report.consolidated_text:
            lines.append("## Contenido Consolidado")
            lines.append("")
            lines.append("```")
            lines.append(report.consolidated_text)
            lines.append("```")
            lines.append("")

        lines.append("## Resumen")
        lines.append("")
        lines.append(report.summary)
        lines.append("")
        lines.append(f"*Generado: {self._format_datetime(report.generated_at)}*")

        return "\n".join(lines)

    def _format_datetime(self, dt) -> str:
        """Format datetime for display."""
        if dt is None:
            return "N/A"
        return dt.strftime("%Y-%m-%d %H:%M:%S")


def format_report(report: SessionReport, format: str = "text") -> str:
    """Format a session report.

    Args:
        report: SessionReport to format
        format: Output format ('text' or 'markdown')

    Returns:
        Formatted report string
    """
    if format == "markdown":
        return MarkdownReportFormatter().format(report)
    return TextReportFormatter().format(report)
