# Pizzara

**Sistema Inteligente de Captura y Análisis de Clases**

Captura, preserva y analiza contenido de pizarra durante clases. Gestiona sesiones, realiza OCR, identifica docentes y genera informes.

---

## Requisitos previos

- Python 3.11 o superior
- Tesseract OCR
- Cámara web (USB o integrada)
- Sistema operativo: Linux, macOS o Windows

---

## Paso 1 — Instalar dependencias del sistema

### Ubuntu / Debian

```bash
sudo apt update
sudo apt install tesseract-ocr tesseract-ocr-spa libopencv-dev python3-opencv
```

### macOS

```bash
brew install tesseract
```

### Windows

Descarga Tesseract desde https://github.com/UB-Mannheim/tesseract/wiki
Agrega la carpeta `C:\Program Files\Tesseract-OCR` al PATH del sistema.

---

## Paso 2 — Crear entorno virtual e instalar Python

```bash
# Crear entorno virtual
python3 -m venv .venv

# Activar entorno (Linux/macOS)
source .venv/bin/activate

# Activar entorno (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Instalar dependencias
pip install -r requirements.txt
```

---

## Paso 3 — Verificar instalación

```bash
python -m src.main --help
```

Deberías ver la lista de comandos disponibles.

---

## Uso básico

### Iniciar una sesión de clase

```bash
python -m src.main start --teacher-name "Profesor García"
```

Esto crea una sesión y la inicia automáticamente.

### Capturar la pizarra

```bash
python -m src.main capture
```

Guarda una foto de la pizarra en la sesión activa.

### Ver estado del sistema

```bash
python -m src.main status
```

### Pausar y reanudar sesión

```bash
python -m src.main session pause
python -m src.main session resume
```

### Finalizar sesión

```bash
python -m src.main session end
```

### Ver todas las sesiones

```bash
python -m src.main session list
```

---

## Comandos disponibles

| Comando | Descripción |
|---------|-------------|
| `status` | Muestra el estado actual |
| `start` | Crea e inicia una sesión |
| `capture` | Captura la pizarra |
| `session` | Gestionar sesiones (list, pause, resume, end) |
| `session list` | Lista las sesiones recientes |
| `teacher` | Registrar docentes |
| `gesture` | Configurar gestos |
| `report` | Generar informes |
| `report generate <id>` | Genera informe de una sesión |
| `review` | Revisar y corregir resultados OCR |
| `shared` | Gestionar conocimiento compartido |

Ver todos los comandos:

```bash
python -m src.main --help
python -m src.main session --help
python -m src.main report --help
```

---

## Registro de docente

```bash
# Registro guiado por cámara
python -m src.main teacher register

# Registro manual
python -m src.main teacher register --manual
```

---

## Generar informe de una sesión

```bash
# Lista sesiones para ver sus IDs
python -m src.main session list

# Genera informe de la sesión 1
python -m src.main report generate 1
```

---

## Archivos y datos

Los datos se guardan localmente:

- Imágenes: `data/capturas/YYYY-MM-DD/`
- Base de datos: `data/pizzara.db`

Nada se envía a servidores externos.

---

## Solución de problemas

### "No module named 'src'"

Asegúrate de activar el entorno virtual:

```bash
source .venv/bin/activate
```

### "Tesseract not found"

Verifica que Tesseract esté instalado y accesible:

```bash
tesseract --version
```

En Windows, reinstala y agrega Tesseract al PATH.

### "Camera not available"

Verifica que la cámara esté conectada y que OpenCV la detecte:

```bash
python -c "import cv2; print(cv2.__version__)"
```

---

## Arquitectura

```
src/
├── models/       # Entidades de dominio
├── services/     # Lógica de negocio
├── cli/          # Comandos de terminal
└── lib/          # Configuración y utilidades

data/
├── capturas/     # Imágenes originales
└── pizzara.db    # Base de datos SQLite
```

Los componentes de IA (OCR, reconocimiento facial, gestos) están abstraídos para permitir sustitución sin modificar el resto del sistema.

---

## Licencia

CC BY-SA
