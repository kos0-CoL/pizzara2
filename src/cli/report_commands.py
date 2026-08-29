"""Report CLI commands.

Implements T073: Report generation CLI for US6.
"""
import asyncio
import click
from pathlib import Path
from rich.console import Console
from rich.table import Table

from src.services.report_service import get_report_service
from src.templates.report_template import format_report
from src.lib.logging_config import get_logger

console = Console()
logger = get_logger(__name__)


@click.group(name="report")
def report_group() -> None:
    """Report generation commands."""
    pass


@report_group.command("generate")
@click.argument("session_id", type=int)
@click.option("--format", "-f", type=click.Choice(["text", "markdown"]), default="text", help="Output format")
@click.option("--output", "-o", type=click.Path(), help="Output file path")
def generate_report(session_id: int, format: str, output: str) -> None:
    """Generate a report for a session."""
    async def _generate():
        service = get_report_service()
        report = await service.generate_report(session_id)

        if not report:
            console.print(f"[red]Session {session_id} not found[/red]")
            return

        formatted = format_report(report, format)

        if output:
            Path(output).write_text(formatted)
            console.print(f"[green]Report saved to:[/green] {output}")
        else:
            console.print(formatted)

    asyncio.run(_generate())


@report_group.command("list")
def list_reports() -> None:
    """List sessions available for reporting."""
    async def _list():
        from src.services.sesion_service import get_sesion_service
        service = get_sesion_service()
        sessions = await service.list_sessions(days=30)

        if not sessions:
            console.print("[dim]No sessions found[/dim]")
            return

        table = Table(title="Sessions Available for Reports")
        table.add_column("ID", style="cyan")
        table.add_column("Date", style="green")
        table.add_column("State", style="yellow")
        table.add_column("Teacher", style="white")
        table.add_column("Duration", style="dim")

        for s in sessions:
            from datetime import timedelta
            dur = ""
            if s.duracion_segundos:
                td = timedelta(seconds=s.duracion_segundos)
                hours, remainder = divmod(td.seconds, 3600)
                minutes, seconds = divmod(remainder, 60)
                if hours:
                    dur = f"{hours}h {minutes}m"
                else:
                    dur = f"{minutes}m {seconds}s"

            teacher = str(s.docente_id) if s.docente_id else "[dim]N/A[/dim]"
            table.add_row(
                str(s.id),
                s.fecha_inicio.strftime("%Y-%m-%d %H:%M") if s.fecha_inicio else "N/A",
                s.estado.value,
                teacher,
                dur,
            )

        console.print(table)

    asyncio.run(_list())


@report_group.command("preview")
@click.argument("session_id", type=int)
def preview_report(session_id: int) -> None:
    """Show report preview (statistics only)."""
    async def _preview():
        service = get_report_service()
        report = await service.generate_report(session_id)

        if not report:
            console.print(f"[red]Session {session_id} not found[/red]")
            return

        table = Table(title=f"Report Preview - Session {session_id}")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Teacher", report.teacher_name or f"ID {report.teacher_id}" or "N/A")
        table.add_row("Duration", f"{report.duracion_minutos:.1f} min")
        table.add_row("State", report.estado)
        table.add_row("Total Captures", str(report.statistics.total_capturas))
        table.add_row("  Manual", str(report.statistics.manual_capturas))
        table.add_row("  Automatic", str(report.statistics.automatic_capturas))
        table.add_row("OCR Results", str(len(report.ocr_results)))
        table.add_row("  Detected", str(report.statistics.detected_text))
        table.add_row("  Uncertain", str(report.statistics.uncertain_text))
        table.add_row("  Unrecognized", str(report.statistics.unrecognized_text))
        table.add_row("Corrections", str(report.statistics.correction_count))

        console.print(table)
        console.print("")
        console.print(f"[dim]Run 'pizzara report generate {session_id}' for full report[/dim]")

    asyncio.run(_preview())


@report_group.command("summary")
@click.argument("session_id", type=int)
def report_summary(session_id: int) -> None:
    """Show only the summary section of a report."""
    async def _summary():
        service = get_report_service()
        report = await service.generate_report(session_id)

        if not report:
            console.print(f"[red]Session {session_id} not found[/red]")
            return

        console.print("[bold]Summary[/bold]")
        console.print(report.summary)

    asyncio.run(_summary())
