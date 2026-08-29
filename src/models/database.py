"""SQLite database schema and connection management.

Implements T010: Setup database schema and migrations framework.
"""
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator, Optional

import aiosqlite

from src.lib.config import get_config
from src.lib.logging_config import get_logger

logger = get_logger(__name__)

DATABASE_VERSION = 1

# Schema definition
SCHEMA_SQL = """
-- SesionClase: Represents a class session
CREATE TABLE IF NOT EXISTS sesion_clase (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha_inicio TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_fin TIMESTAMP NULL,
    duracion_segundos INTEGER NULL,
    docente_id INTEGER NULL,
    estado TEXT NOT NULL DEFAULT 'inactiva'
        CHECK(estado IN ('inactiva', 'activa', 'pausada', 'finalizada')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (docente_id) REFERENCES perfil_docente(id)
);

-- Event log for session state transitions
CREATE TABLE IF NOT EXISTS sesion_evento (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sesion_id INTEGER NOT NULL,
    tipo TEXT NOT NULL,
    timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    datos TEXT NULL,
    FOREIGN KEY (sesion_id) REFERENCES sesion_clase(id) ON DELETE CASCADE
);

-- Captura: Represents a whiteboard capture
CREATE TABLE IF NOT EXISTS captura (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sesion_id INTEGER NOT NULL,
    timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ruta_imagen_original TEXT NOT NULL,
    ruta_imagen_procesada TEXT NULL,
    ancho_px INTEGER NOT NULL,
    alto_px INTEGER NOT NULL,
    tipo_trigger TEXT NOT NULL DEFAULT 'manual'
        CHECK(tipo_trigger IN ('manual', 'automatico', 'programado')),
    deteccion_cambio BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (sesion_id) REFERENCES sesion_clase(id) ON DELETE CASCADE
);

-- ResultadoOCR: OCR processing result
CREATE TABLE IF NOT EXISTS resultado_ocr (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    captura_id INTEGER NOT NULL UNIQUE,
    texto_reconocido TEXT NOT NULL,
    confianza_general REAL NOT NULL,
    idioma TEXT NOT NULL DEFAULT 'spa',
    clasificacion TEXT NOT NULL DEFAULT 'detectado'
        CHECK(clasificacion IN ('detectado', 'incierto', 'no_reconocido')),
    metadatos_ocr TEXT NULL,
    correccion_texto TEXT NULL,
    corregido_por TEXT NULL,
    corregido_en TIMESTAMP NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (captura_id) REFERENCES captura(id) ON DELETE CASCADE
);

-- ElementoGrafico: Non-text visual elements
CREATE TABLE IF NOT EXISTS elemento_grafico (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    captura_id INTEGER NOT NULL,
    tipo TEXT NOT NULL
        CHECK(tipo IN ('linea', 'flecha', 'cuadro', 'circulo', 'diagrama')),
    coordenadas TEXT NOT NULL,
    confianza REAL NOT NULL,
    etiqueta TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (captura_id) REFERENCES captura(id) ON DELETE CASCADE
);

-- PerfilDocente: Teacher profile
CREATE TABLE IF NOT EXISTS perfil_docente (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    registro_activo BOOLEAN NOT NULL DEFAULT TRUE,
    umbral_reconocimiento REAL NOT NULL DEFAULT 0.6,
    ultimo_registro TIMESTAMP NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- GestoPersonalizado: Custom gesture command mapping
CREATE TABLE IF NOT EXISTS gesto_personalizado (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    docente_id INTEGER NOT NULL,
    nombre_gesto TEXT NOT NULL,
    comando_asociado TEXT NOT NULL,
    descripcion_movimiento TEXT NULL,
    umbral_deteccion REAL NOT NULL DEFAULT 0.7,
    datos_entrenamiento TEXT NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (docente_id) REFERENCES perfil_docente(id) ON DELETE CASCADE
);

-- PreferenciaDocente: Teacher preferences
CREATE TABLE IF NOT EXISTS preferencia_docente (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    docente_id INTEGER NOT NULL,
    clave TEXT NOT NULL,
    valor TEXT NOT NULL,
    tipo_dato TEXT NOT NULL DEFAULT 'texto'
        CHECK(tipo_dato IN ('booleano', 'entero', 'real', 'texto', 'opcion')),
    descripcion TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (docente_id) REFERENCES perfil_docente(id) ON DELETE CASCADE,
    UNIQUE(docente_id, clave)
);

-- ConocimientoCompartido: Shared knowledge resources
CREATE TABLE IF NOT EXISTS conocimiento_compartido (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo_recurso TEXT NOT NULL
        CHECK(tipo_recurso IN ('gesto', 'configuracion', 'modelo_facial', 'modelo_ocr')),
    origen_docente_id INTEGER NOT NULL,
    nombre TEXT NOT NULL,
    descripcion TEXT NULL,
    datos_recurso TEXT NOT NULL,
    licencia_uso TEXT NOT NULL DEFAULT 'cc_by_sa',
    validado_por TEXT NULL,
    fecha_contribucion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_validacion TIMESTAMP NULL,
    usos_count INTEGER NOT NULL DEFAULT 0,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    privacidad TEXT NOT NULL DEFAULT 'institution'
        CHECK(privacidad IN ('private', 'institution', 'public')),
    FOREIGN KEY (origen_docente_id) REFERENCES perfil_docente(id) ON DELETE CASCADE
);

-- SesionDocenteIdentificado: Teacher identification for sessions
CREATE TABLE IF NOT EXISTS sesion_docente_identificado (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sesion_id INTEGER NOT NULL,
    docente_id INTEGER NOT NULL,
    metodo_identificacion TEXT NOT NULL DEFAULT 'manual'
        CHECK(metodo_identificacion IN ('facial', 'manual')),
    timestamp_identificacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (sesion_id) REFERENCES sesion_clase(id) ON DELETE CASCADE,
    FOREIGN KEY (docente_id) REFERENCES perfil_docente(id) ON DELETE CASCADE
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_sesion_estado ON sesion_clase(estado);
CREATE INDEX IF NOT EXISTS idx_sesion_docente ON sesion_clase(docente_id);
CREATE INDEX IF NOT EXISTS idx_sesion_fecha ON sesion_clase(fecha_inicio);
CREATE INDEX IF NOT EXISTS idx_captura_sesion ON captura(sesion_id);
CREATE INDEX IF NOT EXISTS idx_captura_timestamp ON captura(timestamp);
CREATE INDEX IF NOT EXISTS idx_evento_sesion ON sesion_evento(sesion_id);
CREATE INDEX IF NOT EXISTS idx_gesto_docente ON gesto_personalizado(docente_id);
CREATE INDEX IF NOT EXISTS idx_conocimiento_tipo ON conocimiento_compartido(tipo_recurso);
CREATE INDEX IF NOT EXISTS idx_docente_ident_sesion ON sesion_docente_identificado(sesion_id);
"""


class Database:
    """Async SQLite database manager."""

    _instance: Optional["Database"] = None
    _connection: Optional[aiosqlite.Connection] = None
    _lock: asyncio.Lock = asyncio.Lock()

    def __new__(cls) -> "Database":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def initialize(self, db_path: Optional[Path] = None) -> None:
        """Initialize database connection and run migrations."""
        if self._connection is not None:
            return

        if db_path is None:
            db_path = get_config().storage.db_path

        db_path.parent.mkdir(parents=True, exist_ok=True)

        self._connection = await aiosqlite.connect(str(db_path))
        self._connection.row_factory = aiosqlite.Row

        # Enable foreign keys
        await self._connection.execute("PRAGMA foreign_keys = ON")

        # Run schema
        await self._connection.executescript(SCHEMA_SQL)
        await self._connection.commit()

        logger.info(f"Database initialized at {db_path}")

    async def close(self) -> None:
        """Close database connection."""
        if self._connection:
            await self._connection.close()
            self._connection = None
            logger.info("Database connection closed")

    async def connection(self) -> aiosqlite.Connection:
        """Get database connection, initializing if needed."""
        if self._connection is None:
            await self.initialize()
        return self._connection  # type: ignore

    @asynccontextmanager
    async def transaction(self) -> AsyncGenerator[aiosqlite.Connection, None]:
        """Context manager for database transactions."""
        conn = await self.connection()
        try:
            yield conn
            await conn.commit()
        except Exception:
            await conn.rollback()
            raise

    @classmethod
    async def reset(cls) -> None:
        """Reset singleton instance (for testing)."""
        if cls._instance and cls._instance._connection:
            await cls._instance._connection.close()
        cls._instance = None
        cls._connection = None


# Global database instance
db = Database()


async def get_db() -> aiosqlite.Connection:
    """Get database connection."""
    return await db.connection()


@asynccontextmanager
async def get_transaction() -> AsyncGenerator[aiosqlite.Connection, None]:
    """Get a transaction context."""
    async with db.transaction() as conn:
        yield conn
