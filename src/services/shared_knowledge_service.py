"""Shared knowledge service for collaborative training.

Implements T081: ConocimientoCompartido service for US8.
Implements T082: Contribution workflow.
Implements T083: Privacy controls.
Implements T084: Adoption workflow.
Implements T085: Attribution tracking.
Implements Principio 8: collaborative learning with privacy controls.
"""
from datetime import datetime
from typing import Optional, Sequence
import json

from src.models.database import get_db, get_transaction
from src.models.conocimiento_compartido import ConocimientoCompartido
from src.services.base_repository import BaseRepository
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


# Valid resource types for shared knowledge
RESOURCE_TYPES = {"gesto", "configuracion", "modelo_facial", "modelo_ocr"}

# Privacy levels
PRIVACY_PRIVATE = "private"
PRIVACY_INSTITUTION = "institution"
PRIVACY_PUBLIC = "public"


class ConocimientoCompartidoRepository(BaseRepository[ConocimientoCompartido]):
    """Repository for ConocimientoCompartido entities."""

    def __init__(self) -> None:
        super().__init__(ConocimientoCompartido, "conocimiento_compartido")

    async def get_by_type(
        self,
        tipo: str,
        active_only: bool = True,
    ) -> Sequence[ConocimientoCompartido]:
        """Get resources by type."""
        db = await get_db()
        query = "SELECT * FROM conocimiento_compartido WHERE tipo_recurso = ?"
        if active_only:
            query += " AND activo = 1"
        query += " ORDER BY fecha_contribucion DESC"

        async with db.execute(query, (tipo,)) as cursor:
            rows = await cursor.fetchall()
            return [ConocimientoCompartido.from_row(dict(row)) for row in rows]

    async def get_by_origin(
        self,
        docente_id: int,
    ) -> Sequence[ConocimientoCompartido]:
        """Get resources contributed by a teacher."""
        db = await get_db()
        async with db.execute(
            "SELECT * FROM conocimiento_compartido WHERE origen_docente_id = ? ORDER BY fecha_contribucion DESC",
            (docente_id,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [ConocimientoCompartido.from_row(dict(row)) for row in rows]


class SharedKnowledgeService:
    """Service for shared knowledge management.

    Per Principio 8: collaborative learning with privacy controls.
    Per Principio 16: privacy by design.
    """

    def __init__(self) -> None:
        self._repo = ConocimientoCompartidoRepository()

    async def contribute_resource(
        self,
        docente_id: int,
        tipo_recurso: str,
        nombre: str,
        datos_recurso: str,
        descripcion: Optional[str] = None,
        licencia: str = "cc_by_sa",
        privacidad: str = PRIVACY_INSTITUTION,
    ) -> ConocimientoCompartido:
        """Contribute a resource to shared knowledge.

        Args:
            docente_id: Contributing teacher ID
            tipo_recurso: Resource type (gesto, configuracion, etc.)
            nombre: Resource name
            datos_recurso: Serialized resource data
            descripcion: Human-readable description
            licencia: License type
            privacidad: Privacy level

        Returns:
            Created shared knowledge entry
        """
        if tipo_recurso not in RESOURCE_TYPES:
            raise ValueError(f"Invalid resource type: {tipo_recurso}")

        recurso = ConocimientoCompartido(
            tipo_recurso=tipo_recurso,
            origen_docente_id=docente_id,
            nombre=nombre,
            descripcion=descripcion,
            datos_recurso=datos_recurso,
            licencia_uso=licencia,
            privacidad=privacidad,
            activo=True,
        )

        async with get_transaction() as conn:
            cursor = await conn.execute(
                """INSERT INTO conocimiento_compartido
                   (tipo_recurso, origen_docente_id, nombre, descripcion,
                    datos_recurso, licencia_uso, privacidad, activo)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    recurso.tipo_recurso,
                    recurso.origen_docente_id,
                    recurso.nombre,
                    recurso.descripcion,
                    recurso.datos_recurso,
                    recurso.licencia_uso,
                    recurso.privacidad,
                    recurso.activo,
                ),
            )
            await conn.commit()
            recurso.id = cursor.lastrowid

        logger.info(f"Resource contributed: {recurso.nombre} by teacher {docente_id}")
        return recurso

    async def get_resource(self, recurso_id: int) -> Optional[ConocimientoCompartido]:
        """Get a shared resource by ID."""
        return await self._repo.get_by_id(recurso_id)

    async def list_resources(
        self,
        tipo: Optional[str] = None,
        active_only: bool = True,
    ) -> Sequence[ConocimientoCompartido]:
        """List shared resources."""
        if tipo:
            return await self._repo.get_by_type(tipo, active_only)
        db = await get_db()
        query = "SELECT * FROM conocimiento_compartido"
        if active_only:
            query += " WHERE activo = 1"
        query += " ORDER BY fecha_contribucion DESC"
        async with db.execute(query) as cursor:
            rows = await cursor.fetchall()
            return [ConocimientoCompartido.from_row(dict(row)) for row in rows]

    async def get_my_contributions(
        self,
        docente_id: int,
    ) -> Sequence[ConocimientoCompartido]:
        """Get resources contributed by a teacher."""
        return await self._repo.get_by_origin(docente_id)

    async def adopt_resource(
        self,
        recurso_id: int,
        docente_id: int,
    ) -> dict:
        """Adopt a shared resource.

        Returns adoption info including how to use the resource.
        """
        recurso = await self._repo.get_by_id(recurso_id)
        if not recurso:
            return {"success": False, "error": "Resource not found"}

        if not recurso.activo:
            return {"success": False, "error": "Resource is inactive"}

        # Check privacy
        if recurso.privacidad == PRIVACY_PRIVATE:
            return {"success": False, "error": "Resource is private"}

        # Increment usage count
        db = await get_db()
        await db.execute(
            "UPDATE conocimiento_compartido SET usos_count = usos_count + 1 WHERE id = ?",
            (recurso_id,),
        )
        await db.commit()

        logger.info(f"Resource {recurso_id} adopted by teacher {docente_id}")

        return {
            "success": True,
            "resource_id": recurso_id,
            "resource_name": recurso.nombre,
            "resource_type": recurso.tipo_recurso,
            "datos_recurso": recurso.datos_recurso,
            "contributed_by": recurso.origen_docente_id,
            "licencia": recurso.licencia_uso,
        }

    async def validate_resource(
        self,
        recurso_id: int,
        validator_name: str,
    ) -> ConocimientoCompartido:
        """Mark a resource as validated by institution."""
        recurso = await self._repo.get_by_id(recurso_id)
        if not recurso:
            raise ValueError(f"Resource {recurso_id} not found")

        recurso.validado_por = validator_name
        recurso.fecha_validacion = datetime.utcnow()

        await self._repo.update(recurso_id, {
            "validado_por": validator_name,
            "fecha_validacion": recurso.fecha_validacion,
        })

        logger.info(f"Resource {recurso_id} validated by {validator_name}")
        return recurso

    async def deactivate_resource(self, recurso_id: int) -> bool:
        """Deactivate a shared resource."""
        recurso = await self._repo.get_by_id(recurso_id)
        if not recurso:
            return False

        recurso.activo = False
        await self._repo.update(recurso_id, {"activo": False})
        logger.info(f"Resource {recurso_id} deactivated")
        return True

    async def update_privacy(
        self,
        recurso_id: int,
        privacidad: str,
    ) -> bool:
        """Update resource privacy level."""
        if privacidad not in (PRIVACY_PRIVATE, PRIVACY_INSTITUTION, PRIVACY_PUBLIC):
            raise ValueError(f"Invalid privacy level: {privacidad}")

        recurso = await self._repo.get_by_id(recurso_id)
        if not recurso:
            return False

        await self._repo.update(recurso_id, {"privacidad": privacidad})
        logger.info(f"Resource {recurso_id} privacy set to {privacidad}")
        return True


# Global service instance
_shared_knowledge_service: Optional[SharedKnowledgeService] = None


def get_shared_knowledge_service() -> SharedKnowledgeService:
    """Get the shared knowledge service singleton."""
    global _shared_knowledge_service
    if _shared_knowledge_service is None:
        _shared_knowledge_service = SharedKnowledgeService()
    return _shared_knowledge_service
