"""Capture CLI commands.

Implements T039: CLI commands for capture.
"""
import asyncio
import click
from rich.console import Console
from rich.table import Table

from src.services.capture_service import get_capture_service
from src.services.sesion_service import get_sesion_service
from src.services.manual_capture import get_manual_capture
from src.models.captura import TriggerType
from src.lib.logging_config import get_logger

console = Console()
logger = get_logger(__name__)


def format_datetime(dt) -> str:
    """Format datetime for display."""
    if dt is None:
        return "N/A"
    from datetime import datetime
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt.replace("Z", "+00:00"))
    return dt.strftime("%Y-%m-%d %H:%M:%S")


@click.group(name="capture")
def capture_group() -> None:
    """Capture management commands."""
    pass


@capture_group.command("manual")
@click.option("--session-id", type=int, help="Session ID (uses active session if not specified)")
@click.option("--test-image", type=click.Path(exists=True), help="Use test image file instead of camera")
def manual_capture(session_id: int, test_image: str) -> None:
    """Trigger a manual capture."""
    async def _capture():
        sesion_service = get_sesion_service()
        capture_service = get_capture_service()
        manual = get_manual_capture()

        # Get session ID
        if not session_id:
            session = await sesion_service.get_active_session()
            if not session:
                console.print("[red]No active session. Specify --session-id[/red]")
                return
            session_id = session.id

        if test_image:
            # Use test image
            import os
            image_data = open(test_image, "rb").read()
            result = await manual.trigger_from_data(
                sesion_id=session_id,
                image_data=image_data,
                width=1920,  # Assume standard test size
                height=1080,
            )
        else:
            result = await manual.trigger(sesion_id)

        if result:
            console.print(f"[green]Capture created:[/green] {result['id']}")
            console.print(f"  Path: {result['path']}")
            console.print(f"  Timestamp: {format_datetime(result['timestamp'])}")
            console.print(f"  Resolution: {result['width']}x{result['height']}")
        else:
            console.print("[yellow]Capture failed:[/yellow] camera unavailable or error")

    asyncio.run(_capture())


@capture_group.command("list")
@click.argument("session_id", type=int)
@click.option("--type", "trigger_type", type=click.Choice(["manual", "automatico", "programado"]), help="Filter by trigger type")
@click.option("--limit", type=int, default=100, help="Maximum number of captures to show")
def list_captures(session_id: int, trigger_type: str, limit: int) -> None:
    """List captures for a session."""
    async def _list():
        capture_service = get_capture_service()

        captures = await capture_service.get_session_captures(session_id, limit)

        if trigger_type:
            from src.models.captura import TriggerType
            trigger_enum = TriggerType(trigger_type)
            captures = [c for c in captures if c.tipo_trigger == trigger_enum]

        if not captures:
            console.print("[dim]No captures found[/dim]")
            return

        table = Table(title=f"Captures for Session {session_id}")
        table.add_column("ID", style="cyan")
        table.add_column("Timestamp", style="green")
        table.add_column("Trigger", style="magenta")
        table.add_column("Size", style="yellow")
        table.add_column("Original Path", style="dim")

        for c in captures:
            size_str = f"{c.ancho_px}x{c.alto_px}" if c.ancho_px and c.alto_px else "N/A"
            table.add_row(
                str(c.id),
                format_datetime(c.timestamp),
                c.tipo_trigger.value,
                size_str,
                c.ruta_imagen_original[:50] + "..." if len(c.ruta_imagen_original) > 50 else c.ruta_imagen_original,
            )

        console.print(table)
        console.print(f"\n[dim]{len(captures)} capture(s)[/dim]")

    asyncio.run(_list())


@capture_group.command("count")
@click.argument("session_id", type=int)
def capture_count(session_id: int) -> None:
    """Show capture count for a session."""
    async def _count():
        capture_service = get_capture_service()
        count = await capture_service.get_capture_count(session_id)
        console.print(f"[green]Session {session_id}:[/green] {count} capture(s)")

    asyncio.run(_count())


@capture_group.command("view")
@click.argument("capture_id", type=int)
def view_capture(capture_id: int) -> None:
    """Show details of a specific capture."""
    async def _view():
        capture_service = get_capture_service()
        captura = await capture_service.get_capture(capture_id)

        if not captura:
            console.print(f"[red]Capture {capture_id} not found[/red]")
            return

        table = Table(title=f"Capture {capture_id} Details")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Session ID", str(captura.sesion_id))
        table.add_row("Timestamp", format_datetime(captura.timestamp))
        table.add_row("Trigger Type", captura.tipo_trigger.value)
        table.add_row("Change Detection", "Yes" if captura.deteccion_cambio else "No")
        table.add_row("Width (px)", str(captura.ancho_px))
        table.add_row("Height (px)", str(captura.alto_px))
        table.add_row("Original Path", captura.ruta_imagen_original)

        if captura.ruta_imagen_procesada:
            table.add_row("Processed Path", captura.ruta_imagen_procesada)

        console.print(table)

    asyncio.run(_view())


@capture_group.command("auto")
@click.option("--session-id", type=int, required=True, help="Session ID")
@click.option("--enable/--disable", default=True, help="Enable or disable automatic capture")
def auto_capture(session_id: int, enable: bool) -> None:
    """Enable or disable automatic capture mode."""
    if enable:
        console.print(f"[green]Automatic capture enabled for session {session_id}[/green]")
        console.print("[dim]Note: This starts a monitoring loop. Press Ctrl+C to stop.[/dim]")
        console.print("[dim]For testing only — full implementation in US4 integration.[/dim]")
    else:
        console.print(f"[yellow]Automatic capture disabled for session {session_id}[/yellow]")
