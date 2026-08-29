# User Story 4 — Detailed Specification: Identificación y Seguimiento del Docente

**Extracted from**: `specs/001-pizzara-spec/spec.md`
**Priority**: P4
**Feature Branch**: `001-pizzara-spec`
**Created**: 2026-08-29
**Status**: Draft — SPEC-DRIVEN-SD4

---

## Overview

This document provides detailed specification for User Story 4: Teacher Identification and Tracking.

**User Story** (from spec.md):
> Como docente, quiero poder registrar mi identidad en el sistema mediante reconocimiento facial (con alternativa manual si es necesario) y que durante la clase el sistema pueda seguir mi posición frente a la cámara para saber cuándo estoy presente y activo, para que el sistema pueda asociar mis acciones conmigo y proporcionar funcionalidades personalizadas.

---

## 1. Functional Requirements

### 1.1 Teacher Registration (Identificación del Docente)

#### FR-US4-001: Registro Facial Guiado

El sistema DEBE proporcionar un proceso guiado de registro facial que:
- Solicite al docente colocarse frente a la cámara
- Capture entre 5 y 10 imágenes de ejemplo en diferentes ángulos
- Validar que cada imagen contiene un rostro legible
- Extraer descriptores faciales (no imágenes crudas)
- Almacenar descriptores asociados al perfil del docente
- Permitir al docente revisar y eliminar muestras

**Implementación**: Almacenar vectores de características faciales (embeddings), NO imágenes. Esto cumple con Principio 16 (Privacidad).

#### FR-US4-002: Umbral de Reconocimiento Configurable

El sistema DEBE permitir que cada docente configure su umbral de reconocimiento facial:
- Rango: 0.1 (muy permisivo) a 0.99 (muy estricto)
- Valor predeterminado: 0.6
- El docente DEBE poder ajustarlo según sus condiciones de iluminación
- El umbral DEBE almacenarse en el perfil del docente

#### FR-US4-003: Fallback Manual

El sistema DEBE proporcionar alternativa manual cuando:
- El reconocimiento facial falla (ningún docente reconocido)
- El docente no desea usar reconocimiento facial
- Las condiciones de iluminación no permiten reconocimiento confiable
- El docente está identificado por primera vez

La identificación manual DEBE:
- Permitir seleccionar el docente de una lista de perfiles
- Crear un registro de identificación manual para la sesión
- Estar disponible sin importar el estado del componente de reconocimiento facial

#### FR-US4-004: Identificación Opcional

El sistema DEBE permitir sesiones sin identificación:
- Un docente puede usar el sistema de forma anónima
- Las capturas y sesiones funcionan igual sin identificación
- La identificación solo es necesaria para funciones personalizables (gestos, preferencias)

### 1.2 Teacher Tracking (Seguimiento del Docente)

#### FR-US4-005: Seguimiento de Posición

El sistema DEBE proporcionar seguimiento de la posición del docente durante sesiones activas:
- Mantener un bounding box con la posición del docente
- Actualizar la posición en cada frame procesado
- Distinguir al docente de otras personas (alumnos) cuando sea posible
- El tracking DEBE ser independiente del reconocimiento facial

**Nota**: La tecnología de tracking se investigará según Principio 10 antes de implementación. No se asume DeepFace, MediaPipe, ni ningún tracker específico.

#### FR-US4-006: Manejo de Pérdida de Tracking

El sistema DEBE manejar escenarios de pérdida de tracking:
- Pérdida temporal: cuando el docente sale del campo visual brevemente
- Recuperación automática: re-adquirir tracking cuando el docente regresa
- Entrada/salida: detectar cuando el docente entra o sale del frame
- Oclusiones: manejar cuando el docente es parcialmente bloqueado por objetos/alumnos

El sistema NO DEBE requerir re-identificación facial completa para recuperar tracking.

#### FR-US4-007: Estados de Tracking

El sistema DEBE mantener estados de tracking claros:

| Estado | Descripción | Comportamiento |
|--------|-------------|----------------|
| `BUSCANDO` | Buscando docente en frame | Detección activa |
| `SEGUINDO` | Docente encontrado y rastreado | Actualización continua |
| `PERDIDO` | Tracking perdido | Intento de recuperación |
| `RECUPERADO` | Tracking recuperado | Regreso a SEGUINDO |
| `FUERA` | Docente salió del frame | Espera re-entrada |
| `FINALIZADO` | Tracking terminado | Sesión continúa sin tracking |

### 1.3 Integration with Sessions

#### FR-US4-008: Identificación al Iniciar Sesión

Cuando se inicia una sesión:
1. El sistema DEBE intentar identificar automáticamente al docente frente a la cámara
2. Si se identifica: asociar docente a la sesión con método 'facial'
3. Si no se identifica: ofrecer selección manual o sesión anónima
4. La identificación DEBE guardarse en `SesionDocenteIdentificado`

#### FR-US4-009: Visualización de Estado

La interfaz DEBE mostrar:
- Si el docente está identificado y quién
- Estado actual del tracking
- Método de identificación usado
- Confianza del reconocimiento

### 1.4 Robustness (Principio 14)

#### FR-US4-010: Degradación Graceful

Según Principio 14, el fallo de cualquier componente de IA NO DEBE bloquear funciones críticas:

| Componente Fallido | Impacto | Fallback |
|--------------------|---------|----------|
| Reconocimiento facial | No hay identificación automática | Identificación manual disponible |
| Tracking | No hay seguimiento de posición | Sesión continúa sin tracking |
| Cámara | No hay captura | Error visible, retry automático |

---

## 2. Data Model Extensions

### 2.1 Extended PerfilDocente

```python
class PerfilDocente:
    id: int
    nombre: str
    registro_facial_activo: bool = False
    descriptores_faciales: Optional[str] = None  # JSON serialized embeddings
    umbral_reconocimiento: float = 0.6  # 0.1 - 0.99
    ultimo_reconocimiento: Optional[datetime] = None
    metadatos_registro: Optional[str] = None  # JSON with registration info
    registro_activo: bool = True
    created_at: datetime
    updated_at: datetime
```

**Nota**: `descriptores_faciales` almacena vectores matemáticos, NO imágenes. Esto cumple Principio 16.

### 2.2 SesionDocenteIdentificado (New Table)

```sql
CREATE TABLE sesion_docente_identificado (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sesion_id INTEGER NOT NULL,
    docente_id INTEGER NOT NULL,
    metodo_identificacion TEXT NOT NULL CHECK(metodo_identificacion IN ('facial', 'manual')),
    confianza_reconocimiento REAL,
    timestamp_identificacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (sesion_id) REFERENCES sesion_clase(id),
    FOREIGN KEY (docente_id) REFERENCES perfil_docente(id)
);
```

### 2.3 SeguimientoDocente (New Table)

```sql
CREATE TABLE seguimiento_docente (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sesion_id INTEGER NOT NULL,
    docente_id INTEGER,
    estado_seguimiento TEXT NOT NULL,
    posicion_x INTEGER,
    posicion_y INTEGER,
    ancho INTEGER,
    alto INTEGER,
    confianza_seguimiento REAL,
    timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (sesion_id) REFERENCES sesion_clase(id),
    FOREIGN KEY (docente_id) REFERENCES perfil_docente(id)
);
```

---

## 3. Service Interfaces

### 3.1 TeacherIdentificationService

```python
class TeacherIdentificationService(ABC):
    """Abstract service for teacher identification."""

    async def register_teacher(
        self,
        nombre: str,
        imagenes_ejemplo: list[bytes],
    ) -> TeacherRegistrationResult:
        """Register new teacher with facial samples.

        Args:
            nombre: Teacher's display name
            imagenes_ejemplo: List of facial sample images (5-10 recommended)

        Returns:
            TeacherRegistrationResult with status and created profile
        """
        pass

    async def identify_teacher(
        self,
        frame: bytes,
    ) -> Optional[TeacherIdentity]:
        """Attempt to identify a teacher from camera frame.

        Args:
            frame: Camera frame to analyze

        Returns:
            TeacherIdentity if recognized, None otherwise
        """
        pass

    def is_available(self) -> bool:
        """Check if facial recognition is available."""
        pass
```

### 3.2 TeacherTrackingService

```python
class TeacherTrackingService(ABC):
    """Abstract service for teacher position tracking."""

    async def start_tracking(
        self,
        session_id: int,
        initial_frame: bytes,
    ) -> TrackingState:
        """Start tracking a teacher in a session.

        Args:
            session_id: Session to track within
            initial_frame: First frame to analyze

        Returns:
            Initial tracking state
        """
        pass

    async def update_tracking(
        self,
        frame: bytes,
    ) -> TrackingUpdate:
        """Update tracking with new frame.

        Args:
            frame: New camera frame

        Returns:
            TrackingUpdate with position and confidence
        """
        pass

    async def stop_tracking(self) -> None:
        """Stop tracking and release resources."""
        pass

    async def recover_tracking(
        self,
        frame: bytes,
    ) -> TrackingState:
        """Recover tracking after temporary loss.

        Args:
            frame: Frame to re-acquire tracking

        Returns:
            Recovered tracking state
        """
        pass
```

---

## 4. Acceptance Criteria

### AC-US4-001: Registro Facial Exitoso

**Given** un docente no registrado,
**When** inicia el proceso de registro facial,
**And** captura 5-10 imágenes válidas de su rostro,
**Then** el sistema almacena sus descriptores faciales,
**And** el docente puede ser reconocido posteriormente.

### AC-US4-002: Reconocimiento en Sesión

**Given** un docente registrado con descriptores faciales,
**When** se inicia una sesión y el docente está frente a la cámara,
**Then** el sistema lo identifica automáticamente,
**And** lo asocia a la sesión con método 'facial'.

### AC-US4-003: Fallback Manual

**Given** el sistema no puede identificar automáticamente al docente,
**When** el docente selecciona su perfil manualmente,
**Then** la sesión se asocia al docente con método 'manual',
**And** todas las funciones del sistema están disponibles.

### AC-US4-004: Recuperación de Tracking

**Given** el sistema está siguiendo al docente,
**When** el docente sale temporalmente del frame,
**And** regresa dentro de los 30 segundos,
**Then** el sistema recupera el tracking automáticamente,
**And** no requiere re-identificación.

### AC-US4-005: Sesión sin Identificación

**Given** un docente que prefiere no identificarse,
**When** inicia una sesión sin reconocimiento facial,
**Then** el sistema permite capturar y procesar sin identificación,
**And** todas las capturas se guardan asociadas a la sesión.

### AC-US4-006: Robustez ante Fallos

**Given** el componente de reconocimiento facial falla,
**When** un docente intenta iniciar sesión,
**Then** el sistema muestra mensaje de fallback,
**And** permite identificación manual,
**And** la sesión puede continuar normalmente.

---

## 5. Edge Cases

### EC-US4-001: Múltiples Rostros en Frame

**Given** hay múltiples personas frente a la cámara,
**When** el sistema intenta identificar,
**Then** prioriza el rostro más centrado en el frame,
**And** asume que es el docente.

### EC-US4-002: Iluminación Pobre

**Given** las condiciones de luz son insuficientes,
**When** se intenta reconocimiento facial,
**Then** el sistema notifica al docente,
**And** sugiere ajustar iluminación o usar fallback manual.

### EC-US4-003: Docente No Registrado Detectado

**Given** una persona no registrada está frente a la cámara,
**When** se intenta identificación,
**Then** el sistema retorna None,
**And** ofrece opciones: registro o sesión anónima.

### EC-US4-004: Cambios Físicos del Docente

**Given** un docente cambió apariencia significativamente (corte de cabello, gafas),
**When** se intenta reconocimiento,
**Then** si el umbral configurado es alto, puede fallar,
**And** el docente puede re-entrenar sus descriptores.

### EC-US4-005: Alumnos en Frame

**Given** hay alumnos visibles en el frame junto al docente,
**When** el tracking está activo,
**Then** el sistema prioriza la persona más consistente con tracking previo,
**And** puede usar tamaño/posición para distinguir docente de alumnos.

---

## 6. Success Criteria

### SC-US4-001: Tiempo de Registro

El 80% de los docentes DEBEN poder completar el registro facial en menos de 3 minutos.

### SC-US4-002: Precisión de Reconocimiento

En condiciones de iluminación estándar, el sistema DEBE identificar correctamente al docente registrado el 90% de las veces.

### SC-US4-003: Recuperación de Tracking

Cuando el docente sale del frame y regresa dentro de 30 segundos, el tracking DEBE recuperarse automáticamente en el 95% de los casos.

### SC-US4-004: Funcionalidad Sin IA

Cuando el reconocimiento facial falla, el sistema DEBE mantener el 100% de funcionalidad crítica (captura, sesiones).

---

## 7. Technical Notes

### TN-US4-001: Selección de Tecnología de Tracking

Según Principio 10, la tecnología de tracking se investigará antes de implementar. Candidatos a investigar:
- ByteTrack
- BoT-SORT
- DeepSORT
- OC-SORT
- Soluciones personalizadas basadas en detección +卡尔曼滤波

Criterios de selección (Principio 3):
- Simplicidad de implementación
- Velocidad de procesamiento
- Precisión en tracking
- Consumo de recursos
- Ejecución local sin GPU
- Licencia open source

### TN-US4-002: Frecuencia de Reconocimiento

El reconocimiento facial NO se ejecuta en todos los frames. Frecuencias sugeridas:
- Al iniciar sesión: reconocimiento obligatorio
- Durante sesión: cada 5-10 segundos o al detectar cambio de persona
- Tracking: más frecuente (cada frame o cada N frames según rendimiento)

### TN-US4-003: Privacidad de Datos

Según Principio 16:
- NO almacenar imágenes faciales crudas
- Almacenar solo descriptores/embeddings
- Minimizar retención de frames con rostros
- Permitir eliminación de datos faciales bajo solicitud

---

## 8. Dependencies

- **Models**: `PerfilDocente` (existing), `SesionClase` (existing)
- **New Models**: `SesionDocenteIdentificado`, `SeguimientoDocente`
- **Services**: `CameraService` (existing), `SessionService` (existing)
- **New Services**: `TeacherIdentificationService`, `TeacherTrackingService`
- **CLI**: `teacher_commands.py` (to be created)
- **Contracts**: `teacher-identification.md`, `tracking.md` (created)

---

## 9. Not in Scope

- Reconocimiento de emociones
- Análisis de expresiones faciales
- Identificación de múltiples docentes simultáneamente
- Integración con sistemas de asistencia
- Almacenamiento de video de sesiones
