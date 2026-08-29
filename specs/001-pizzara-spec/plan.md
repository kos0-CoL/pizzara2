# Implementation Plan: Pizzara — Sistema Inteligente de Captura y Análisis de Clases

**Branch**: `[001-pizzara-spec]` | **Date**: 2026-08-29 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/[###-feature-name]/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command. See `.specify/templates/plan-template.md` for the execution workflow.

## Summary

Pizzara is a desktop application for educational environments that enables teachers to capture, preserve, and analyze whiteboard content during classes. The system manages sessions, captures images (manual and automatic), performs OCR, allows teacher identity verification and tracking, supports configurable gesture and conventional controls, and generates reports and summaries. Built with Python 3.11 using OpenCV, Tesseract OCR, and SQLite for local storage, targeting affordable hardware like Raspberry Pi 4.

## Technical Context

**Language/Version**: Python 3.11 (chosen for simplicity, extensive libraries for computer vision and OCR, and cross-platform compatibility)

**Primary Dependencies**: 
- OpenCV (for camera access and basic image processing)
- Tesseract OCR (for text extraction, open source and locally executable)
- Pillow/Pillow-SIMD (for image handling)
- Flask or FastAPI (for lightweight web interface if needed)
- SQLite (for local storage of session data and metadata)

**Storage**: Local file system for images and SQLite database for session metadata, OCR results, and configuration

**Testing**: pytest for backend logic, with potential for simple UI testing frameworks

**Target Platform**: Linux (Raspberry Pi or similar affordable hardware) as primary target, with compatibility for Windows and macOS for development and testing

**Project Type**: Desktop application with optional web interface components

**Performance Goals**: 
- Process and OCR a typical classroom whiteboard capture (<2MP image) in under 2 seconds on target hardware
- Support basic gesture recognition at 10+ fps
- Allow concurrent access to session data from multiple interface points (desktop, tablet)

**Constraints**: 
- Must run on hardware costing under $150 (Raspberry Pi 4 level or equivalent)
- Storage requirements: <1GB per week of typical classroom use
- Must function adequately in typical classroom lighting conditions
- Network independence: core functionality must work without internet connectivity

**Scale/Scope**: 
- Designed for single classroom deployment (1-30 students)
- Single teacher/user per instance
- Weekly data accumulation target: <500MB for typical usage

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- [x] Principio 1 - Simplicidad primero: Se propone Python 3.11 y dependencias lightweight para reducir complejidad técnica
- [x] Principio 2 - Visión funcional completa: ¿Se están preservando todas las funcionalidades importantes para implementación progresiva?
- [x] Principio 3 - Investigar antes de decidir: Se investigaron alternativas para lenguaje, dependencias, almacenamiento, plataforma y rendimiento
- [x] Principio 4 - Gratis y local: Se priorizan herramientas gratuitas, open source y procesamiento local cuando es razonable
- [x] Principio 5 - Sin punto único de fallo: Las funciones críticas pueden ejecutarse mediante interfaz convencional (gestos, botón, teclado)
- [x] Principio 6 - Separación entrada/lógica: Los comandos del sistema están separados conceptualmente de su mecanismo de entrada
- [x] Principio 7 - Docente como participante: Los docentes pueden participar en su registro, identificación, configuración de comandos y entrenamiento de gestos
- [x] Principio 8 - Aprendizaje colaborativo: El sistema contempla que varios docentes aporten ejemplos para mejorar capacidades compartidas
- [x] Principio 9 - Identificación y seguimiento separados: La identificación y seguimiento del docente se tratan como problemas diferentes
- [x] Principio 10 - Investigar tracking: Se ha acordado investigar alternativas de tracking antes de decidir implementación específica
- [x] Principio 11 - IA modular: Los componentes de IA están desacoplados conceptualmente para permitir su sustitución
- [x] Principio 12 - Preservación original: Se conservan las capturas originales sin destruir evidencia mediante FR-003
- [x] Principio 13 - Desarrollo incremental: Se están construyendo capacidades verticales completas y verificables mediante Spec-Driven Development
- [x] Principio 14 - Evitar sobreingeniería: Se están evitando microservicios, sistemas distribuidos, colas, múltiples bases de datos y capas innecesarias
- [x] Principio 15 - Observabilidad: Los errores son fáciles de diagnosticar mediante revisión humana y escenarios de validación
- [x] Principio 16 - Privacidad: Se tratan los datos sensibles con almacenamiento local, minimización de datos y controles de privacidad
- [x] Principio 17 - Rendimiento práctico: La solución está orientada a hardware de consumo razonable — Raspberry Pi 4 como objetivo primario, procesamiento local, OCR <2s, gestos 10+fps
- [x] Principio 18 - Compatibilidad futura: Se evitan decisiones que bloqueen la incorporación posterior de funcionalidades
- [x] Principio 19 - No inventar requisitos: Se identifican ambigüedades para clarificación en lugar de inventar soluciones
- [x] Principio 20 - No implementar durante Constitution: Se abstuvo de crear código, endpoints, modelos o instalar tecnologías durante esta fase

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
# [REMOVE IF UNUSED] Option 1: Single project (DEFAULT)
src/
├── models/
├── services/
├── cli/
└── lib/

tests/
├── contract/
├── integration/
└── unit/

# [REMOVE IF UNUSED] Option 2: Web application (when "frontend" + "backend" detected)
backend/
├── src/
│   ├── models/
│   ├── services/
│   └── api/
└── tests/

frontend/
├── src/
│   ├── components/
│   ├── pages/
│   └── services/
└── tests/

# [REMOVE IF UNUSED] Option 3: Mobile + API (when "iOS/Android" detected)
api/
└── [same as backend above]

ios/ or android/
└── [platform-specific structure: feature modules, UI flows, platform tests]
```

**Structure Decision**: Selected Option 1: Single project (DEFAULT) structure. The concrete layout follows the src/ and tests/ directories as shown in the template.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |
