"""Review CLI commands.

Implements T076: Capture viewer CLI for US7.
"""
import asyncio
import click
from rich.console import Console
from rich.table import Table

from src.services.review_service import get_review_service
from src.lib.logging_config import get_logger

console = Console()
logger = get_logger(__name__)


@click.group(name="review")
def review_group() -> None:
    """Review and correction commands."""
    pass


@review_group.command("captures")
@click.argument("session_id", type=int)
def list_captures_for_review(session_id: int) -> None:
    """List all captures in a session for review."""
    async def _list():
        service = get_review_service()
        captures = await service.get_captures_for_review(session_id)

        if not captures:
            console.print(f"[yellow]No captures in session {session_id}[/yellow]")
            return

        table = Table(title=f"Captures in Session {session_id}")
        table.add_column("ID", style="cyan")
        table.add_column("Time", style="green")
        table.add_column("Type", style="yellow")
        table.add_column("OCR", style="white")

        for c in captures:
            ocr_status = "[dim]No OCR[/dim]"
            if c.deteccion_cambio:
                ocr_status = "[dim]Change detected[/dim]"

            table.add_row(
                str(c.id),
                c.timestamp.strftime("%H:%M:%S") if c.timestamp else "N/A",
                c.tipo_trigger.value,
                ocr_status,
            )

        console.print(table)

    asyncio.run(_list())


@review_group.command("view")
@click.argument("captura_id", type=int)
def view_capture(captura_id: int) -> None:
    """View capture details and OCR result."""
    async def _view():
        service = get_review_service()
        result = await service.get_capture_with_ocr(captura_id)

        if not result:
            console.print(f"[red]Capture {captura_id} not found[/red]")
            return

        captura, ocr = result

        from rich.table import Table
        table = Table(title=f"Capture #{captura_id}")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Session", str(captura.sesion_id))
        table.add_row("Time", captura.timestamp.strftime("%Y-%m-%d %H:%M:%S") if captura.timestamp else "N/A")
        table.add_row("Trigger", captura.tipo_trigger.value)
        table.add_row("Size", f"{captura.ancho_px}x{captura.alto_px}px")
        table.add_row("Image", captura.ruta_imagen_original)

        console.print(table)

        if ocr:
            console.print("")
            console.print("[bold]OCR Result[/bold]")
            console.print(f"  Confidence: {ocr.confianza_general:.0%}")
            console.print(f"  Classification: {ocr.clasificacion.value}")
            console.print(f"  Text: {ocr.texto_reconocido or '[empty]'}")

            if ocr.correccion_texto:
                console.print("")
                console.print("[yellow]Corrected:[/yellow]")
                console.print(f"  {ocr.correccion_texto}")
                console.print(f"  By: {ocr.corregido_por}")
                console.print(f"  At: {ocr.corregido_en.strftime('%Y-%m-%d %H:%M') if ocr.corregido_en else 'N/A'}")
        else:
            console.print("")
            console.print("[dim]No OCR result for this capture[/dim]")

    asyncio.run(_view())


@review_group.command("correct")
@click.argument("captura_id", type=int)
@click.argument("corrected_text")
@click.option("--author", default="teacher", help="Name of person making correction")
def correct_ocr(captura_id: int, corrected_text: str, author: str) -> None:
    """Apply correction to OCR result."""
    async def _correct():
        service = get_review_service()
        result = await service.apply_correction(
            captura_id=captura_id,
            corrected_text=corrected_text,
            corrector_name=author,
        )

        if result:
            console.print(f"[green]Correction applied to capture {captura_id}[/green]")
            console.print(f"  Corrected by: {author}")
        else:
            console.print(f"[red]Failed to apply correction[/red]")

    asyncio.run(_correct())


@review_group.command("audit")
@click.option("--session-id", type=int, help="Filter by session")
@click.option("--captura-id", type=int, help="Filter by capture")
def view_audit(session_id: int, captura_id: int) -> None:
    """View audit trail for corrections."""
    async def _audit():
        service = get_review_service()
        trail = await service.get_audit_trail(
            captura_id=captura_id,
            session_id=session_id,
        )

        if not trail:
            console.print("[dim]No audit records found[/dim]")
            return

        table = Table(title="Correction Audit Trail")
        table.add_column("Timestamp", style="cyan")
        table.add_column("Type", style="yellow")
        table.add_column("Details", style="white")

        import json
        for entry in trail:
            datos = entry.get("datos", "{}")
            try:
                parsed = json.loads(datos)
                details = str(parsed)
            except:
                details = datos

            table.add_row(
                entry.get("timestamp", "N/A"),
                entry.get("tipo", "unknown"),
                details[:60] + "..." if len(details) > 60 else details,
            )

        console.print(table)

    asyncio.run(_audit())


@review_group.command("uncertain")
@click.argument("session_id", type=int)
def list_uncertain(session_id: int) -> None:
    """List captures with uncertain OCR."""
    async def _uncertain():
        service = get_review_service()
        uncertain = await service.get_uncertain_captures(session_id)

        if not uncertain:
            console.print("[dim]No uncertain OCR results[/dim]")
            return

        table = Table(title=f"Uncertain OCR in Session {session_id}")
        table.add_column("Capture", style="cyan")
        table.add_column("Confidence", style="yellow")
        table.add_column("Text Preview", style="white")

        for captura, ocr in uncertain:
            table.add_row(
                str(captura.id),
                f"{ocr.confianza_general:.0%}",
                (ocr.texto_reconocido or "")[:50] + "...",
            )

        console.print(table)

    asyncio.run(_uncertain())
