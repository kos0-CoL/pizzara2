"""OCR CLI commands.

Implements T047: CLI commands for OCR processing.
"""
import asyncio
import click
from rich.console import Console
from rich.table import Table

from src.services.ocr_processing import get_ocr_processing_service
from src.services.capture_service import get_capture_service
from src.models.resultado_ocr import ContentClassification
from src.lib.logging_config import get_logger

console = Console()
logger = get_logger(__name__)


def format_confidence(conf: float) -> str:
    """Format confidence as percentage with color."""
    pct = conf * 100
    if pct >= 80:
        return f"[green]{pct:.1f}%[/green]"
    elif pct >= 40:
        return f"[yellow]{pct:.1f}%[/yellow]"
    else:
        return f"[red]{pct:.1f}%[/red]"


def get_classification_color(clasificacion: ContentClassification) -> str:
    """Get color for classification."""
    colors = {
        ContentClassification.DETECTADO: "green",
        ContentClassification.INCIERTO: "yellow",
        ContentClassification.NO_RECONOCIDO: "red",
    }
    return colors.get(clasificacion, "white")


@click.group(name="ocr")
def ocr_group() -> None:
    """OCR processing commands."""
    pass


@ocr_group.command("process")
@click.argument("capture_id", type=int)
def process_ocr(capture_id: int) -> None:
    """Process OCR for a capture."""
    async def _process():
        service = get_ocr_processing_service()
        result = await service.process_capture(capture_id)

        if result.success:
            ocr = result.ocr_result
            console.print(f"[green]OCR processed for capture {capture_id}:[/green]")
            console.print(f"  Confidence: {format_confidence(ocr.confianza_general)}")
            console.print(f"  Classification: [{get_classification_color(ocr.clasificacion)}]{ocr.clasificacion.value}[/]")
            console.print(f"  Language: {ocr.idioma}")

            if ocr.texto_reconocido:
                text_preview = ocr.texto_reconocido[:100]
                if len(ocr.texto_reconocido) > 100:
                    text_preview += "..."
                console.print(f"  Text: {text_preview}")
            else:
                console.print("  [dim]No text detected[/dim]")
        else:
            console.print(f"[red]OCR processing failed:[/red] {result.error}")

    asyncio.run(_process())


@ocr_group.command("batch")
@click.argument("session_id", type=int)
@click.option("--limit", type=int, default=100, help="Maximum captures to process")
def batch_process_ocr(session_id: int, limit: int) -> None:
    """Process OCR for all captures in a session."""
    async def _batch():
        capture_service = get_capture_service()
        ocr_service = get_ocr_processing_service()

        # Get captures
        captures = await capture_service.get_session_captures(session_id, limit)

        if not captures:
            console.print(f"[yellow]No captures found for session {session_id}[/yellow]")
            return

        console.print(f"Processing OCR for {len(captures)} capture(s)...")

        success_count = 0
        fail_count = 0

        for captura in captures:
            result = await ocr_service.process_capture(captura.id)
            if result.success:
                success_count += 1
            else:
                fail_count += 1
                console.print(f"  [red]Failed capture {captura.id}:[/red] {result.error}")

        console.print(f"\n[green]Processed: {success_count} successful[/green]")
        if fail_count > 0:
            console.print(f"[red]Failed: {fail_count}[/red]")


@ocr_group.command("view")
@click.argument("capture_id", type=int)
def view_ocr(capture_id: int) -> None:
    """View OCR result for a capture."""
    async def _view():
        service = get_ocr_processing_service()
        ocr = await service.get_ocr_result(capture_id)

        if not ocr:
            console.print(f"[yellow]No OCR result for capture {capture_id}[/yellow]")
            return

        table = Table(title=f"OCR Result for Capture {capture_id}")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Confidence", format_confidence(ocr.confianza_general))
        table.add_row("Classification", f"[{get_classification_color(ocr.clasificacion)}]{ocr.clasificacion.value}[/]")
        table.add_row("Language", ocr.idioma)

        console.print(table)

        # Show text
        if ocr.texto_reconocido:
            console.print("\n[cyan]Recognized Text:[/cyan]")
            console.print(ocr.texto_reconocido)
        else:
            console.print("\n[dim]No text recognized[/dim]")

        # Show correction if exists
        if ocr.correccion_texto:
            console.print("\n[green]Corrected Text:[/green]")
            console.print(ocr.correccion_texto)

    asyncio.run(_view())


@ocr_group.command("status")
def ocr_status() -> None:
    """Check OCR service availability."""
    from src.services.ocr_service import get_ocr_service

    service = get_ocr_service()
    available = service.is_available()

    if available:
        console.print("[green]OCR service is available[/green]")
    else:
        console.print("[yellow]OCR service is not available[/yellow]")
        console.print("[dim]Install Tesseract OCR to enable text extraction[/dim]")


@ocr_group.command("classify")
@click.argument("confidence", type=float)
def classify_confidence(confidence: float) -> None:
    """Classify content based on confidence score."""
    service = get_ocr_processing_service()
    classification = service.classify_content(confidence)

    color = get_classification_color(classification)
    console.print(f"Confidence {confidence:.2f} → [{color}]{classification.value}[/]")
