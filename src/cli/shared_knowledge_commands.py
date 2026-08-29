"""Shared knowledge CLI commands.

Implements T086: Shared knowledge management CLI for US8.
"""
import asyncio
import click
from rich.console import Console
from rich.table import Table

from src.services.shared_knowledge_service import get_shared_knowledge_service
from src.lib.logging_config import get_logger

console = Console()
logger = get_logger(__name__)


@click.group(name="shared")
def shared_group() -> None:
    """Shared knowledge management commands."""
    pass


@shared_group.command("contribute")
@click.argument("docente_id", type=int)
@click.argument("tipo")
@click.argument("nombre")
@click.argument("datos")
@click.option("--description", help="Resource description")
@click.option("--license", default="cc_by_sa", help="License type")
@click.option("--privacy", type=click.Choice(["private", "institution", "public"]), default="institution", help="Privacy level")
def contribute(docente_id: int, tipo: str, nombre: str, datos: str, description: str, license: str, privacy: str) -> None:
    """Contribute a resource to shared knowledge."""
    async def _contribute():
        service = get_shared_knowledge_service()
        try:
            resource = await service.contribute_resource(
                docente_id=docente_id,
                tipo_recurso=tipo,
                nombre=nombre,
                datos_recurso=datos,
                descripcion=description,
                licencia=license,
                privacidad=privacy,
            )
            console.print(f"[green]Resource contributed:[/green] ID {resource.id}")
            console.print(f"  Name: {resource.nombre}")
            console.print(f"  Type: {resource.tipo_recurso}")
            console.print(f"  Privacy: {resource.privacidad}")
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")

    asyncio.run(_contribute())


@shared_group.command("list")
@click.option("--tipo", help="Filter by type (gesto, configuracion, etc.)")
def list_resources(tipo: str) -> None:
    """List shared resources."""
    async def _list():
        service = get_shared_knowledge_service()
        resources = await service.list_resources(tipo=tipo if tipo else None)

        if not resources:
            console.print("[dim]No shared resources found[/dim]")
            return

        table = Table(title="Shared Knowledge Resources")
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="green")
        table.add_column("Type", style="yellow")
        table.add_column("Privacy", style="magenta")
        table.add_column("Uses", style="white")
        table.add_column("Validated", style="dim")

        for r in resources:
            validated = "[green]Yes[/green]" if r.fecha_validacion else "[dim]No[/dim]"
            table.add_row(
                str(r.id),
                r.nombre,
                r.tipo_recurso.value if hasattr(r.tipo_recurso, 'value') else str(r.tipo_recurso),
                r.privacidad,
                str(r.usos_count),
                validated,
            )

        console.print(table)

    asyncio.run(_list())


@shared_group.command("view")
@click.argument("recurso_id", type=int)
def view_resource(recurso_id: int) -> None:
    """View shared resource details."""
    async def _view():
        service = get_shared_knowledge_service()
        resource = await service.get_resource(recurso_id)

        if not resource:
            console.print(f"[red]Resource {recurso_id} not found[/red]")
            return

        from rich.table import Table
        table = Table(title=f"Resource {recurso_id}")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("ID", str(resource.id))
        table.add_row("Name", resource.nombre)
        table.add_row("Type", str(resource.tipo_recurso.value if hasattr(resource.tipo_recurso, 'value') else resource.tipo_recurso))
        table.add_row("Description", resource.descripcion or "[dim]N/A[/dim]")
        table.add_row("Contributed by", str(resource.origen_docente_id))
        table.add_row("License", resource.licencia_uso)
        table.add_row("Privacy", resource.privacidad)
        table.add_row("Uses", str(resource.usos_count))
        table.add_row("Validated by", resource.validado_por or "[dim]Not validated[/dim]")
        table.add_row("Active", "[green]Yes[/green]" if resource.activo else "[red]No[/red]")

        console.print(table)

    asyncio.run(_view())


@shared_group.command("adopt")
@click.argument("recurso_id", type=int)
@click.argument("docente_id", type=int)
def adopt_resource(recurso_id: int, docente_id: int) -> None:
    """Adopt a shared resource."""
    async def _adopt():
        service = get_shared_knowledge_service()
        result = await service.adopt_resource(recurso_id, docente_id)

        if result["success"]:
            console.print(f"[green]Resource adopted![/green]")
            console.print(f"  Name: {result['resource_name']}")
            console.print(f"  Type: {result['resource_type']}")
        else:
            console.print(f"[red]Failed:[/red] {result.get('error')}")

    asyncio.run(_adopt())


@shared_group.command("validate")
@click.argument("recurso_id", type=int)
@click.argument("validator_name")
def validate_resource(recurso_id: int, validator_name: str) -> None:
    """Mark a resource as validated."""
    async def _validate():
        service = get_shared_knowledge_service()
        try:
            resource = await service.validate_resource(recurso_id, validator_name)
            console.print(f"[green]Resource {recurso_id} validated by {validator_name}[/green]")
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")

    asyncio.run(_validate())


@shared_group.command("privacy")
@click.argument("recurso_id", type=int)
@click.argument("nivel", type=click.Choice(["private", "institution", "public"]))
def update_privacy(recurso_id: int, nivel: str) -> None:
    """Update resource privacy level."""
    async def _privacy():
        service = get_shared_knowledge_service()
        success = await service.update_privacy(recurso_id, nivel)
        if success:
            console.print(f"[green]Privacy updated to '{nivel}'[/green]")
        else:
            console.print(f"[red]Failed to update privacy[/red]")

    asyncio.run(_privacy())


@shared_group.command("deactivate")
@click.argument("recurso_id", type=int)
def deactivate_resource(recurso_id: int) -> None:
    """Deactivate a shared resource."""
    async def _deactivate():
        service = get_shared_knowledge_service()
        success = await service.deactivate_resource(recurso_id)
        if success:
            console.print(f"[green]Resource {recurso_id} deactivated[/green]")
        else:
            console.print(f"[red]Failed to deactivate resource[/red]")

    asyncio.run(_deactivate())


@shared_group.command("my")
@click.argument("docente_id", type=int)
def my_contributions(docente_id: int) -> None:
    """List my contributions."""
    async def _my():
        service = get_shared_knowledge_service()
        resources = await service.get_my_contributions(docente_id)

        if not resources:
            console.print("[dim]No contributions yet[/dim]")
            return

        table = Table(title=f"Contributions by Teacher {docente_id}")
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="green")
        table.add_column("Type", style="yellow")
        table.add_column("Uses", style="white")
        table.add_column("Active", style="dim")

        for r in resources:
            active = "[green]Yes[/green]" if r.activo else "[red]No[/red]"
            table.add_row(
                str(r.id),
                r.nombre,
                r.tipo_recurso.value if hasattr(r.tipo_recurso, 'value') else str(r.tipo_recurso),
                str(r.usos_count),
                active,
            )

        console.print(table)

    asyncio.run(_my())
