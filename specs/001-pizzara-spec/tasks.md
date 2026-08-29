# Tasks: Pizzara — Sistema Inteligente de Captura y Análisis de Clases

**Input**: Design documents from `/specs/001-pizzara-spec/`
**Branch**: `001-pizzara-spec`

**Tech Stack**: Python 3.11 · OpenCV · Tesseract OCR · Pillow · FastAPI · SQLite

**Project Structure**:
```
src/
├── models/          # Entidades de dominio
├── services/        # Lógica de negocio
├── cli/             # Interfaz de línea de comandos
├── lib/             # Utilidades compartidas
tests/
├── unit/
├── integration/
└── contract/
data/
├── capturas/        # Imágenes originales
└── pizzara.db       # Base de datos SQLite
```

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and dependency management

- [x] T001 Create project directory structure per plan.md
- [x] T002 Initialize Python 3.11 virtual environment and install dependencies (opencv-python, pytesseract, pillow, fastapi, uvicorn, aiosqlite)
- [x] T003 Create requirements.txt with pinned versions for all dependencies
- [x] T004 [P] Configure pyproject.toml with project metadata and tool configuration
- [x] T005 [P] Configure pytest and test discovery in pytest.ini
- [x] T006 [P] Configure logging infrastructure in src/lib/logging_config.py
- [x] T007 Create src/main.py entry point with basic CLI argument parsing
- [x] T008 Create data/ directory structure (capturas/, subdirectorios por sesión)
- [x] T009 [P] Create .gitignore for Python and data files

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure required by all user stories

**CRITICAL**: No user story implementation begins until this phase is complete

- [x] T010 Setup SQLite database schema and migrations in src/models/database.py
- [x] T011 [P] Implement SesionClase model in src/models/sesion_clase.py
- [x] T012 [P] Implement Captura model in src/models/captura.py
- [x] T013 [P] Implement ResultadoOCR model in src/models/resultado_ocr.py
- [x] T014 [P] Implement PerfilDocente model in src/models/perfil_docente.py
- [x] T015 [P] Implement GestoPersonalizado model in src/models/gesto_personalizado.py
- [x] T016 [P] Implement PreferenciaDocente model in src/models/preferencia_docente.py
- [x] T017 [P] Implement ConocimientoCompartido model in src/models/conocimiento_compartido.py
- [x] T018 [P] Implement ElementoGrafico model in src/models/elemento_grafico.py
- [x] T019 Create base repository pattern in src/services/base_repository.py
- [x] T020 Setup environment configuration in src/lib/config.py
- [x] T021 Implement command dispatcher abstraction in src/services/command_dispatcher.py (Principio 6)
- [x] T022 Create CameraService stub in src/services/camera_service.py with graceful degradation
- [x] T023 [P] Add error handling and observability infrastructure (Principio 15)
- [x] T024 [P] Add storage service for image file management in src/services/storage_service.py
- [x] T025 Create session state machine validation in src/services/session_state_machine.py

**Checkpoint**: Foundation ready — user story implementation can begin in parallel

---

## Phase 3: User Story 1 — Gestión de Sesiones de Clase (Priority: P1) 🎯 MVP

**Goal**: Allow teachers to create, start, pause, resume, and end class sessions with proper state management and temporal association of captures.

**Independent Test**: Create a session, start it, perform captures, pause, resume, perform more captures, end the session, verify all captures are correctly associated with timestamps and session state transitions are valid.

### Implementation for User Story 1

- [x] T026 [P] [US1] Implement SesionService in src/services/sesion_service.py
- [x] T027 [P] [US1] Create session management CLI commands in src/cli/session_commands.py
- [x] T028 [US1] Implement session state transitions (inactiva→activa, activa→pausada, pausada→activa, activa/finalizada→finalizada)
- [x] T029 [US1] Add duration calculation in SesionClase model
- [x] T030 [US1] Implement session query operations (listar sesiones, consultar por fecha, consultar por docente)
- [x] T031 [US1] Add session event logging for audit trail

**Checkpoint**: User Story 1 independently functional — sessions can be created, managed, and queried

---

## Phase 4: User Story 2 — Captura y Preservación de Contenido (Priority: P2)

**Goal**: Capture whiteboard images manually and automatically when significant changes are detected, preserving originals without destructive modifications.

**Independent Test**: Point camera at whiteboard with content, trigger manual and automatic capture (simulating a change), verify two identical original images are saved with timestamps.

### Implementation for User Story 2

- [x] T032 [P] [US2] Implement CaptureService in src/services/capture_service.py
- [x] T033 [P] [US2] Create manual capture trigger in src/services/manual_capture.py
- [x] T034 [P] [US2] Create automatic capture detection in src/services/change_detector.py (per spec, method not predetermined — placeholder for algorithm)
- [x] T035 [US2] Implement original image preservation (FR-003) — original never modified
- [x] T036 [US2] Implement processed image generation (separate from original)
- [x] T037 [US2] Associate captures with active session and timestamp
- [x] T038 [US2] Add image metadata (dimensions, trigger type, detection flag)
- [x] T039 [US2] Add CLI commands for manual capture in src/cli/capture_commands.py
- [x] T040 [US2] Integrate capture service with session service (associar captura con sesión activa)
- [x] T041 [US2] Add graceful degradation when camera unavailable (Principio 14, FR-014)

**Checkpoint**: User Stories 1 AND 2 independently functional

---

## Phase 5: User Story 3 — Extracción de Texto mediante OCR (Priority: P3)

**Goal**: Extract text from captures via OCR, preserve results with confidence scores, differentiate detected/uncertain/unrecognized content.

**Independent Test**: Capture a whiteboard with clear text, run OCR, verify high confidence result marked as "detectado". Capture whiteboard with blurred text, verify low confidence marked as "incierto". Capture diagram, verify marked as "no reconocido".

### Implementation for User Story 3

- [x] T042 [P] [US3] Create OCR service abstraction in src/services/ocr_service.py (Principio 11 — modular/replaceable)
- [x] T043 [P] [US3] Implement TesseractOCRAdapter in src/services/adapters/tesseract_adapter.py
- [x] T044 [US3] Implement confidence classification logic (detectado > 0.8, incierto 0.4-0.8, no reconocido < 0.4)
- [x] T045 [US3] Store OCR results in ResultadoOCR model with metadata
- [x] T046 [US3] Integrate OCR processing into capture workflow (automatic after capture or on-demand)
- [x] T047 [US3] Add CLI command for OCR processing in src/cli/ocr_commands.py
- [x] T048 [US3] Handle OCR failures gracefully (Principio 14) — capture preserved even if OCR fails
- [x] T049 [US3] Support Spanish language (ISO 639-1: spa) as default per data model

**Checkpoint**: User Stories 1, 2, AND 3 independently functional

---

## Phase 6: User Story 4 — Identificación y Seguimiento del Docente (Priority: P4)

**Goal**: Allow teachers to register identity via facial recognition (with manual fallback) and track teacher position during sessions.

**Independent Test**: Register a new teacher with sample images, verify identity stored. Place teacher in front of camera during session, verify recognized and associated with session. Simulate teacher leaving and returning, verify tracking recovery.

### Implementation for User Story 4

- [x] T050 [P] [US4] Create teacher profile CLI commands in src/cli/teacher_commands.py
- [x] T051 [P] [US4] Create facial recognition service abstraction in src/services/facial_recognition_service.py (Principio 11)
- [x] T052 [P] [US4] Implement face descriptor storage (per Principio 16 — store descriptors, not raw images)
- [x] T053 [US4] Implement PerfilDocente registration workflow with guided capture
- [x] T054 [US4] Implement teacher identification during session start
- [x] T055 [US4] Create tracking service abstraction in src/services/tracker_service.py (Principio 9, Principio 10 — investigate alternatives before implementing)
- [x] T056 [US4] Implement manual teacher identification fallback when facial recognition unavailable
- [x] T057 [US4] Add tracking persistence (recovery after temporary occlusion, Principio 9)
- [x] T058 [US4] Handle tracking failures gracefully (Principio 14) — core functions work without tracking

**Checkpoint**: User Stories 1-5 independently functional

---

## Phase 7: User Story 5 — Control mediante Gestos y Comandos (Priority: P5)

**Goal**: Allow teachers to configure custom gestures for system commands, with guaranteed fallback to conventional interface controls.

**Independent Test**: Configure a gesture for "CAPTURAR", perform the gesture, verify capture occurs. Disable gesture recognition, verify capture still works via button/keyboard.

### Implementation for User Story 5

- [x] T059 [P] [US5] Implement GestoPersonalizado service in src/services/gesto_service.py
- [x] T060 [P] [US5] Create gesture recognition service abstraction in src/services/gesture_recognition_service.py (Principio 11)
- [x] T061 [US5] Implement command-to-gesture mapping in GestoPersonalizado model
- [x] T062 [US5] Create command registry in src/services/command_registry.py (all commands independently triggerable)
- [x] T063 [US5] Implement gesture training workflow with validation
- [x] T064 [US5] Add CLI commands for gesture configuration in src/cli/gesture_commands.py
- [x] T065 [US5] Ensure all commands (INICIAR, PAUSAR, REANUDAR, CAPTURAR, FINALIZAR) work via both gesture and conventional interface
- [x] T066 [US5] Add test for command redundancy (Principio 5, FR-010)

**Checkpoint**: User Stories 1-5 independently functional

---

## Phase 8: User Story 6 — Informes y Resúmenes de Sesiones (Priority: P6)

**Goal**: Generate session reports with teacher, date, duration, capture count, timeline, OCR content, and comprehensible summary.

**Independent Test**: End a session with multiple captures and OCR results, request report generation, verify document includes all required sections.

### Implementation for User Story 6

- [x] T067 [P] [US6] Implement ReportService in src/services/report_service.py
- [x] T068 [P] [US6] Create report template in src/templates/report_template.py
- [x] T069 [US6] Implement timeline compilation from session events
- [x] T070 [US6] Implement OCR content consolidation from all captures
- [x] T071 [US6] Implement basic statistics (capture count, duration, content breakdown)
- [x] T072 [US6] Implement summary generation from OCR results (avoid fabricating information, Principio 15)
- [x] T073 [US6] Add CLI command for report generation in src/cli/report_commands.py
- [x] T074 [US6] Support multiple output formats (text, markdown)

**Checkpoint**: User Stories 1-6 independently functional

---

## Phase 9: User Story 7 — Revisión y Corrección de Resultados (Priority: P7)

**Goal**: Allow teachers to review captures and OCR results, correct errors, and have corrections reflected in future reports.

**Independent Test**: Create session with OCR results containing errors, access review mode, correct text, generate new report, verify corrected text appears.

### Implementation for User Story 7

- [x] T075 [P] [US7] Create ReviewService in src/services/review_service.py
- [x] T076 [P] [US7] Implement capture viewer in src/cli/review_commands.py
- [x] T077 [US7] Implement OCR correction workflow with persistence
- [x] T078 [US7] Add manual review marking for uncertain areas
- [x] T079 [US7] Ensure corrections override automatic OCR in future reports (SC-004: 100%)
- [x] T080 [US7] Add audit trail for human corrections

**Checkpoint**: User Stories 1-7 independently functional

---

## Phase 10: User Story 8 — Entrenamiento Colaborativo (Priority: P8)

**Goal**: Allow teachers to contribute gestures/configurations to shared knowledge, respecting privacy controls.

**Independent Test**: Train a gesture, share it to shared knowledge, have another teacher adopt it, verify attribution and privacy controls.

### Implementation for User Story 8

- [x] T081 [P] [US8] Implement ConocimientoCompartido service in src/services/shared_knowledge_service.py
- [x] T082 [P] [US8] Create contribution workflow for gestures and configurations
- [x] T083 [US8] Implement privacy controls per teacher (Principio 16)
- [x] T084 [US8] Implement adoption workflow for shared resources
- [x] T085 [US8] Add attribution tracking (origen_docente_id, validado_por)
- [x] T086 [US8] Add CLI commands for shared knowledge management in src/cli/shared_knowledge_commands.py

**Checkpoint**: All user stories independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Improvements affecting multiple user stories

- [x] T087 [P] Update README.md with installation and usage instructions
- [x] T088 [P] Create SPEC.md compliance checklist validation
- [x] T089 Run quickstart.md validation scenarios end-to-end
- [x] T090 Verify all functional requirements (FR-001 to FR-015) are addressed by tasks
- [x] T091 Verify all success criteria (SC-001 to SC-006) are addressable
- [x] T092 [P] Performance benchmarking: OCR processing time < 2 seconds per image (SC-001 target)
- [x] T093 [P] Test graceful degradation scenarios (camera, OCR, tracking, gestures)
- [x] T094 Security review: verify no hardcoded secrets, proper file permissions
- [x] T095 Code cleanup and final refactoring pass

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phases 3-10)**: All depend on Foundational completion
- **Polish (Phase 11)**: Depends on all user stories

### User Story Dependencies

| Story | Priority | Depends On | Independent Test |
|-------|----------|-----------|-----------------|
| US1 — Gestión de sesiones | P1 | Phase 2 | Yes |
| US2 — Captura y preservación | P2 | Phase 2 | Yes |
| US3 — OCR | P3 | Phase 2 | Yes |
| US4 — Identificación y seguimiento | P4 | Phase 2 | Yes |
| US5 — Gestos y comandos | P5 | Phase 2 | Yes |
| US6 — Informes | P6 | US1, US2, US3 | Yes |
| US7 — Revisión y corrección | P7 | US1, US3 | Yes |
| US8 — Entrenamiento colaborativo | P8 | US5 | Yes |

### Within Each User Story

1. Models → Services → CLI/Interface
2. Core implementation before integration
3. Story complete before moving to next priority
4. Each story must pass independent test criteria before integration

### Parallel Opportunities

- Phase 1: All tasks marked [P] can run in parallel
- Phase 2: All models (T011-T018) can run in parallel
- Once Phase 2 complete: US1-US5 can all start in parallel
- US6, US7, US8 can start after their dependencies complete

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test US1 independently
5. Deploy/demo if ready

### Incremental Delivery

| Increment | Stories | Deliverable |
|-----------|---------|-------------|
| MVP | US1 | Session management |
| +US2 | US1+US2 | Capture and preservation |
| +US3 | US1+US2+US3 | OCR processing |
| +US4+US5 | US1-5 | Identity, tracking, gestures |
| +US6 | US1-6 | Reports |
| +US7 | US1-7 | Review and correction |
| +US8 | US1-8 | Collaborative training |
| Final | Phases 1-11 | Full system |

### Parallel Team Strategy

With multiple developers after Phase 2 completes:
- Developer A: US1 → US2
- Developer B: US3 → US6
- Developer C: US4 → US5
- Developer D: US7 → US8

---

## Task Count Summary

| Phase | Tasks | User Story | Parallelizable |
|-------|-------|-----------|---------------|
| Setup | T001-T009 | — | 4 |
| Foundational | T010-T025 | — | 11 |
| US1 | T026-T031 | [US1] | 2 |
| US2 | T032-T041 | [US2] | 3 |
| US3 | T042-T049 | [US3] | 2 |
| US4 | T050-T058 | [US4] | 3 |
| US5 | T059-T066 | [US5] | 2 |
| US6 | T067-T074 | [US6] | 2 |
| US7 | T075-T080 | [US7] | 2 |
| US8 | T081-T086 | [US8] | 2 |
| Polish | T087-T095 | — | 4 |
| **Total** | **T095** | | **33 [P]** |

---

## Notes

- Tasks marked [P] can run in parallel across different files
- [Story] label enables traceability from task to user story
- Each user story independently testable per its Independent Test criteria
- Principio 11 (IA modular): OCR and gesture services use adapter/abstraction pattern
- Principio 16 (Privacidad): facial data stored as descriptors, not raw images
- Principio 14 (Robustez): all AI components degrade gracefully, core functions always available
