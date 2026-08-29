"""Base repository pattern for data access.

Implements T019: Create base repository pattern.
"""
from typing import Generic, TypeVar, Type, Optional, Sequence
from dataclasses import is_dataclass

from src.models.database import get_db

T = TypeVar("T")


class BaseRepository(Generic[T]):
    """Base class for all repositories.

    Provides common CRUD operations with type safety.
    """

    def __init__(self, model_class: Type[T], table_name: str):
        """Initialize repository.

        Args:
            model_class: Dataclass model class
            table_name: Database table name
        """
        self._model_class = model_class
        self._table_name = table_name

    def _row_to_model(self, row: dict) -> T:
        """Convert database row to model instance."""
        if hasattr(self._model_class, "from_row"):
            return self._model_class.from_row(row)  # type: ignore
        # Fallback for simple dataclasses
        fields = {k: row.get(k) for k in row.keys() if k != "rowid"}
        return self._model_class(**fields)  # type: ignore

    async def get_by_id(self, id: int) -> Optional[T]:
        """Get entity by ID."""
        db = await get_db()
        async with db.execute(
            f"SELECT * FROM {self._table_name} WHERE id = ?", (id,)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return self._row_to_model(dict(row))
            return None

    async def get_all(self, limit: int = 100, offset: int = 0) -> Sequence[T]:
        """Get all entities with pagination."""
        db = await get_db()
        async with db.execute(
            f"SELECT * FROM {self._table_name} LIMIT ? OFFSET ?",
            (limit, offset),
        ) as cursor:
            rows = await cursor.fetchall()
            return [self._row_to_model(dict(row)) for row in rows]

    async def create(self, data: dict) -> T:
        """Create new entity."""
        db = await get_db()
        columns = list(data.keys())
        placeholders = ", ".join(["?" for _ in columns])
        columns_str = ", ".join(columns)

        cursor = await db.execute(
            f"INSERT INTO {self._table_name} ({columns_str}) VALUES ({placeholders})",
            tuple(data.values()),
        )
        await db.commit()

        return await self.get_by_id(cursor.lastrowid)  # type: ignore

    async def update(self, id: int, data: dict) -> Optional[T]:
        """Update entity by ID."""
        db = await get_db()
        set_clause = ", ".join([f"{k} = ?" for k in data.keys()])

        await db.execute(
            f"UPDATE {self._table_name} SET {set_clause} WHERE id = ?",
            (*data.values(), id),
        )
        await db.commit()

        return await self.get_by_id(id)

    async def delete(self, id: int) -> bool:
        """Delete entity by ID."""
        db = await get_db()
        cursor = await db.execute(
            f"DELETE FROM {self._table_name} WHERE id = ?", (id,)
        )
        await db.commit()
        return cursor.rowcount > 0

    async def count(self) -> int:
        """Count total entities."""
        db = await get_db()
        async with db.execute(
            f"SELECT COUNT(*) as count FROM {self._table_name}"
        ) as cursor:
            row = await cursor.fetchone()
            return row["count"] if row else 0
