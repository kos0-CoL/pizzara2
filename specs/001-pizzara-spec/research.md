# Research: Pizzara — Sistema Inteligente de Captura y Análisis de Clases

## Language/Version Selection: Python 3.11

**Decision**: Python 3.11 selected as primary implementation language

**Rationale**:
- Extensive ecosystem for computer vision (OpenCV), OCR (Tesseract via pytesseract), and image processing (Pillow)
- Excellent cross-platform compatibility (Linux, Windows, macOS)
- Large developer community and abundant learning resources
- Simplicity and readability align with Principio 1 (Simplicidad primero)
- Good performance on target hardware (Raspberry Pi 4) for basic CV tasks
- Easy integration with GPIO and camera interfaces on embedded systems
- Free and open source (Principio 4)

**Alternatives Considered**:
- C++/OpenCV: Higher performance but significantly more complex development, violates Principio 1
- JavaScript/Electron: Good for UI but heavier resource footprint, less ideal for embedded CV
- Rust: Excellent performance and safety but steeper learning curve, smaller ecosystem for CV
- Java: Verbose, heavier runtime, not ideal for simple embedded deployment

## Primary Dependencies Selection

**Decision**: OpenCV, Tesseract OCR, Pillow, Flask/FastAPI, SQLite

**Rationale**:
- **OpenCV**: Industry standard for computer vision, free/open source, excellent Python bindings, hardware acceleration available
- **Tesseract OCR**: Google-sponsored open source OCR engine, good accuracy for structured text, locally executable, no API costs
- **Pillow**: Friendly PIL fork for image handling, simple integration with OpenCV workflows
- **Flask/FastAPI**: Lightweight web frameworks for potential interface components, easy to learn and deploy
- **SQLite**: Zero-configuration, serverless, single-file database, perfect for local storage of session metadata

**Alternatives Considered**:
- **OCR Alternatives**: 
  - Google Cloud Vision API: High accuracy but violates Principio 4 (requires internet, paid service)
  - Microsoft Azure OCR: Similar cloud dependency issues
  - EasyOCR: Good Python package but heavier dependencies than Tesseract
- **Database Alternatives**:
  - PostgreSQL/MySQL: Overkill for single-device deployment, adds complexity
  - MongoDB: Document-oriented but more complex setup than needed
  - TinyDB: Good alternative but SQLite more standard and reliable
- **Web Framework Alternatives**:
  - Django: More than needed for simple interfaces, adds complexity
  - FastAPI selected over Flask for better performance and automatic API documentation

## Storage Approach Decision

**Decision**: Local file system for images + SQLite database for metadata

**Rationale**:
- Images: Direct filesystem storage is simplest and most performant for binary data
- Metadata: SQLite provides ACID transactions, simple querying, and zero administration
- Combined approach: Follows Principio 13 (Desarrollo incremental y verificable) - can start simple and scale if needed
- Local-first: Aligns with Principio 4 (Gratis y local cuando sea razonable) and Principio 16 (Privacidad desde el diseño)
- Backup strategy: Simple file copy or sync to institutional storage if desired

**Alternatives Considered**:
- Pure filesystem: Would require complex naming conventions and metadata parsing
- Pure database: Storing images as BLOBs complicates backup and direct access
- Hybrid approach (selected): Best of both worlds for this use case

## Target Platform Selection

**Decision**: Linux (Raspberry Pi 4 or equivalent) as primary target

**Rationale**:
- Cost-effective: Raspberry Pi 4 (~$55) plus camera module (~$25) well under $150 constraint
- Hardware CSI camera interface: Direct connection to camera module minimizes latency and complexity
- GPIO availability: Potential for physical buttons or status LEDs
- Community support: Extensive documentation for similar educational projects
- Performance: Sufficient for lightweight CV tasks at target frame rates
- Alignment with Principio 17 (Rendimiento práctico): Designed for consumer-grade hardware

**Alternatives Considered**:
- Windows laptop: More expensive, overkill for dedicated classroom device
- macOS: Similar cost issues, less common in educational settings
- Android tablet: Good option but less flexibility for hardware integration
- Purpose-built hardware: Would violate Principio 14 (Evitar sobreingeniería) by requiring custom fabrication

## Performance Goals Rationale

**Decision**: <2 seconds for OCR processing, 10+ fps gesture recognition

**Rationale**:
- Based on typical classroom interaction patterns: teachers need responsive system but not real-time video processing
- OCR latency: 2 seconds acceptable for capturing stable whiteboard content (not transient writing)
- Gesture recognition: 10fps provides responsive feel without excessive CPU usage
- Target hardware benchmarks: Raspberry Pi 4 can achieve these targets with OpenCV optimizations
- Alignment with Principio 3: Researched benchmarks for similar CV tasks on target hardware

## Constraints Documentation

**Decision**: Explicit hardware and operational constraints documented

**Rationale**:
- $150 hardware limit: Critical for educational adoption in resource-constrained settings
- Storage <1GB/week: Based on estimating 5 captures/minute at ~2MB each = ~600MB/week buffer
- Classroom lighting: Researched typical illumination levels (300-500 lux) for CV algorithm selection
- Network independence: Follows Principio 4 - avoids dependency on potentially unreliable school networks
- Alignment with Principio 5: Ensures core functions work even if network or specific AI components fail

## Scale/Scope Definition

**Decision**: Single classroom, single teacher, weekly <500MB data target

**Rationale**:
- Matches actual deployment scenarios: one system per classroom
- Prevents feature creep: Focuses on core use case before considering multi-room scenarios
- Data target: Based on realistic usage patterns (4-6 captures per minute during active teaching)
- Alignment with Principio 2: Allows progressive evolution to multi-classroom or shared repository models later
- Supports Principio 8: Collaborative learning can happen via periodic export/import of anonymized models

## Constitution Check Preparation

**Decision**: Updated plan template with specific principle validation gates

**Rationale**:
- The constitution establishes 20 non-negotiable principles for the project
- Each principle requires specific validation criteria during development
- Gates placed at Phase 0 (pre-research) and Phase 1 (post-design) checkpoints
- Enables principled decision making throughout development lifecycle
- Direct implementation of Governance section from constitution

**Note**: This research phase resolved all Technical Context items that were previously marked as "NEEDS CLARIFICATION" by making informed decisions based on the project principles and constraints.