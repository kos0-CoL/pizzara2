# Data Model: Pizzara — Sistema Inteligente de Captura y Análisis de Clases

## Core Entities

### SesionClase (Class Session)
Represents a specific instance of system usage during a class period.

**Fields**:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT - Unique identifier
- `fecha_inicio`: TIMESTAMP NOT NULL - Session start timestamp
- `fecha_fin`: TIMESTAMP NULL - Session end timestamp (NULL while active)
- `duracion_segundos`: INTEGER NULL - Calculated duration in seconds
- `docente_id`: INTEGER NOT NULL - Foreign key to PerfilDocente
- `estado`: TEXT NOT NULL DEFAULT 'inactiva' - States: 'inactiva', 'activa', 'pausada', 'finalizada'
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP - Record creation timestamp
- `updated_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP - Last update timestamp

**Relationships**:
- One-to-Many with Captura (one session has many captures)
- Many-to-One with PerfilDocente (many sessions belong to one teacher)

**Validation Rules**:
- `fecha_fin` must be >= `fecha_inicio` when both are set
- `estado` must be one of: 'inactiva', 'activa', 'pausada', 'finalizada'
- Transitions valid: inactiva→activa, activa→pausada, activa→finalizada, pausada→activa, pausada→finalizada

### Captura (Capture)
Represents an image taken of the whiteboard at a specific moment.

**Fields**:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT - Unique identifier
- `sesion_id`: INTEGER NOT NULL - Foreign key to SesionClase
- `timestamp`: TIMESTAMP NOT NULL - When capture was taken
- `ruta_imagen_original`: TEXT NOT NULL - Filesystem path to original image
- `ruta_imagen_procesada`: TEXT NULL - Filesystem path to processed image (can be same as original if no processing)
- `ancho_px`: INTEGER NOT NULL - Image width in pixels
- `alto_px`: INTEGER NOT NULL - Image height in pixels
- `tipo_trigger`: TEXT NOT NULL - How capture was initiated: 'manual', 'automatico', 'programado'
- `deteccion_cambio`: BOOLEAN DEFAULT FALSE - Whether automatic trigger was due to detected change
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP - Record creation timestamp

**Relationships**:
- Many-to-One with SesionClase (many captures belong to one session)
- One-to-One with ResultadoOCR (optional - one capture may have OCR results)
- One-to-Many with ElementoGrafico (one capture may have many graphic elements)

**Validation Rules**:
- `ruta_imagen_original` must point to existing file
- If `ruta_imagen_procesada` is set, must point to existing file
- `tipo_trigger` must be one of: 'manual', 'automatico', 'programado'

### ResultadoOCR (OCR Result)
Represents the output of OCR processing on a capture.

**Fields**:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT - Unique identifier
- `captura_id`: INTEGER NOT NULL - Foreign key to Captura
- `texto_reconocido`: TEXT NOT NULL - The recognized text content
- `confianza_general`: REAL NOT NULL - Overall confidence score (0.0 to 1.0)
- `idioma`: TEXT NOT NULL DEFAULT 'spa' - Language used for OCR (ISO 639-1 code)
- `metadatos_ocr`: TEXT NULL - JSON string with detailed OCR metadata (bounding boxes, per-word confidence, etc.)
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP - Record creation timestamp

**Relationships**:
- One-to-One with Captura (each capture has at most one OCR result)

**Validation Rules**:
- `confianza_general` must be between 0.0 and 1.0 inclusive
- `idioma` must be valid ISO 639-1 language code

### ElementoGrafico (Graphic Element)
Represents a non-text visual element identified in a capture (optional enhancement).

**Fields**:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT - Unique identifier
- `captura_id`: INTEGER NOT NULL - Foreign key to Captura
- `tipo`: TEXT NOT NULL - Type of graphic element: 'linea', 'flecha', 'cuadro', 'circulo', 'diagrama'
- `coordenadas`: TEXT NOT NULL - JSON string with position/size data (format depends on tipo)
- `confianza`: REAL NOT NULL - Detection confidence (0.0 to 1.0)
- `etiqueta`: TEXT NULL - Optional label or description of the element
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP - Record creation timestamp

**Relationships**:
- Many-to-One with Captura (many graphic elements belong to one capture)

**Validation Rules**:
- `confianza` must be between 0.0 and 1.0 inclusive
- `tipo` must be one of: 'linea', 'flecha', 'cuadro', 'circulo', 'diagrama'
- `coordenadas` must be valid JSON for the specified tipo

### PerfilDocente (Teacher Profile)
Represents a teacher's identity and preferences in the system.

**Fields**:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT - Unique identifier
- `nombre`: TEXT NOT NULL - Teacher's display name
- `registro_activo`: BOOLEAN NOT NULL DEFAULT TRUE - Whether facial recognition is active
- `umbral_reconocimiento`: REAL NOT NULL DEFAULT 0.6 - Recognition threshold (0.0 to 1.0)
- `ultimo_registro`: TIMESTAMP NULL - Last time facial model was updated
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP - Record creation timestamp
- `updated_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP - Last update timestamp

**Relationships**:
- One-to-Many with SesionClase (one teacher can have many sessions)
- One-to-Many with GestoPersonalizado (one teacher can have many custom gestures)
- One-to-Many with PreferenciaDocente (one teacher can have many preference settings)

**Validation Rules**:
- `nombre` must not be empty
- `umbral_reconocimiento` must be between 0.1 and 0.99
- `registro_activo` determines whether facial recognition features are enabled

### GestoPersonalizado (Custom Gesture)
Represents a gesture configured by a teacher to trigger a system command.

**Fields**:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT - Unique identifier
- `docente_id`: INTEGER NOT NULL - Foreign key to PerfilDocente
- `nombre_gesto`: TEXT NOT NULL - Descriptive name of the gesture (e.g., "mano_abierta")
- `comando_asociado`: TEXT NOT NULL - System command triggered (e.g., "CAPTURAR", "PAUSAR")
- `descripcion_movimiento`: TEXT NULL - Description of how to perform the gesture
- `umbral_deteccion`: REAL NOT NULL DEFAULT 0.7 - Detection sensitivity (0.0 to 1.0)
- `activo`: BOOLEAN NOT NULL DEFAULT TRUE - Whether gesture is currently enabled
- `datos_entrenamiento`: TEXT NULL - Reference to training data or model specifics
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP - Record creation timestamp
- `updated_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP - Last update timestamp

**Relationships**:
- Many-to-One with PerfilDocente (many gestures belong to one teacher)

**Validation Rules**:
- `nombre_gesto` must not be empty
- `comando_asociado` must be valid system command
- `umbral_deteccion` must be between 0.1 and 0.99
- Valid commands: 'INICIAR_SESION', 'PAUSAR_SESION', 'REANUDAR_SESION', 'CAPTURAR_MANUAL', 'FINALIZAR_SESION', 'ACTIVAR_MODO_X', etc.

### PreferenciaDocente (Teacher Preferences)
Represents configurable preferences for a teacher's interaction with the system.

**Fields**:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT - Unique identifier
- `docente_id`: INTEGER NOT NULL - Foreign key to PerfilDocente
- `clave`: TEXT NOT NULL - Preference key (e.g., 'calidad_imagen', 'frecuencia_auto')
- `valor`: TEXT NOT NULL - Preference value (string representation)
- `tipo_dato`: TEXT NOT NULL - Data type: 'booleano', 'entero', 'real', 'texto', 'opcion'
- `descripcion`: TEXT NULL - Human-readable description of what the preference controls
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP - Record creation timestamp
- `updated_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP - Last update timestamp

**Relationships**:
- Many-to-One with PerfilDocente (many preferences belong to one teacher)

**Validation Rules**:
- `clave` must not be empty
- `tipo_dato` must be one of: 'booleano', 'entero', 'real', 'texto', 'opcion'
- `valor` must be compatible with `tipo_dato` (validation logic in application layer)

### ConocimientoCompartido (Shared Knowledge)
Represents models, configurations, or examples contributed by teachers for collective benefit.

**Fields**:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT - Unique identifier
- `tipo_recurso`: TEXT NOT NULL - Type of resource: 'gesto', 'configuracion', 'modelo_facial', 'modelo_ocr'
- `origen_docente_id`: INTEGER NOT NULL - Foreign key to PerfilDocente (teacher who contributed)
- `nombre`: TEXT NOT NULL - Human-readable name of the resource
- `descripcion`: TEXT NULL - Detailed description of what the resource contains
- `datos_recurso`: TEXT NOT NULL - Reference to stored resource (file path, model data, etc.)
- `licencia_uso`: TEXT NOT NULL DEFAULT 'cc_by_sa' - Usage license for shared resource
- `validado_por`: TEXT NULL - Comma-separated list of teacher IDs who have validated this resource
- `fecha_contribucion`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP - When resource was contributed
- `fecha_validacion`: TIMESTAMP NULL - Last validation timestamp
- `usos_count`: INTEGER NOT NULL DEFAULT 0 - Number of times resource has been used by others
- `activo`: BOOLEAN NOT NULL DEFAULT TRUE - Whether resource is currently available for use

**Relationships**:
- Many-to-One with PerfilDocente (many resources contributed by one teacher)

**Validation Rules**:
- `tipo_recurso` must be one of: 'gesto', 'configuracion', 'modelo_facial', 'modelo_ocr'
- `nombre` must not be empty
- `licencia_uso` must be valid license identifier
- `fecha_validacion` must be >= `fecha_contribucion` when both set

## Data Flow Summary

1. **Session Lifecycle**: Docente creates/inicia sesión → realiza actividades (capturas, etc.) → pausa/reanuda según necesita → finaliza sesión
2. **Capture Flow**: Trigger (manual/automatico) → guarda imagen original → opcionalmente procesa imagen → asocia captura a sesión activa → procesa OCR si se configura
3. **Identity Flow**: Docente se registra (opcionalmente con ejemplos faciales) → sistema intenta reconocer durante sesiones → alternativa manual disponible
4. **Gesture Flow**: Docente configura gestos→ sistema detecta gestos durante sesiones→ ejecuta comandos asociados→ redundancia con interfaz convencional
5. **Knowledge Sharing Flow**: Docente contribuye recurso→ sistema valida y almacena→ otros docentes pueden descubrir y usar recurso→ atributión y control de privacidad mantenidos

## Storage Implementation Notes

- **Images**: Stored in filesystem under `./data/capturas/{sesion_id}/` with naming convention `{timestamp}_{trigger_type}.jpg`
- **Database**: Single SQLite file `./data/pizzara.db` containing all tables
- **Backups**: Simple file copy of database + images directory enables complete backup/restore
- **Privacy**: Facial recognition data stored as mathematical descriptors, not raw images (when possible with chosen libraries)
- **Scalability**: Current design supports single-device deployment; horizontal scaling would require revisiting storage assumptions