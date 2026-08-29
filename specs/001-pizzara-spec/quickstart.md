# Quickstart Validation Guide: Pizzara — Sistema Inteligente de Captura y Análisis de Clases

This guide provides runnable validation scenarios to prove the core functionality of the system works end-to-end.

## Prerequisites

- Python 3.11 installed
- Required Python packages: opencv-python, pytesseract, pillow, flask (or fastapi), sqlite3
- Tesseract OCR installed on system (https://github.com/tesseract-ocr/tesseract)
- A camera connected and accessible (tested with `cv2.VideoCapture(0)`)
- A whiteboard or surface with legible text for testing

## Validation Scenarios

### Scenario 1: Session Management

**Objective**: Verify that a user can create, start, pause, resume, and end a session.

**Steps**:
1. Run the session management module: `python -m pizzara.session_manager`
2. Select "Create New Session" → enter teacher name → session created with status 'inactiva'
3. Select "Start Session" → session status changes to 'activa' and start timestamp recorded
4. Select "Pause Session" → session status changes to 'pausada'
5. Select "Resume Session" → session status changes to 'activa'
6. Select "End Session" → session status changes to 'finalizada' and end timestamp recorded
7. Verify that the session duration is calculated correctly

**Expected Outcome**: All session state transitions work as defined in the data model and timestamps are recorded correctly.

### Scenario 2: Manual Capture and OCR

**Objective**: Verify that a user can manually capture an image and extract text via OCR.

**Steps**:
1. Ensure a session is in 'activa' state
2. Point camera at a whiteboard with clear, legible text (e.g., "Hello World 123")
3. Select "Manual Capture" via interface or press designated key/gesture
4. System saves original image and optionally processed image
5. System runs OCR on the captured image
6. System stores OCR result with confidence score and text classification

**Expected Outcome**:
- Original image is saved without destructive modifications
- OCR result contains "Hello World 123" with high confidence (>0.8)
- Text is classified as "detectado" (high confidence)
- Capture is associated with the active session

### Scenario 3: Automatic Capture Trigger

**Objective**: Verify that the system can automatically capture when significant changes are detected in the whiteboard.

**Steps**:
1. Ensure a session is in 'activa' state and automatic capture is enabled
2. Point camera at a whiteboard with static content (e.g., a fixed diagram)
3. Wait for no automatic captures (system should not trigger on static scene)
4. Change the whiteboard content significantly (e.g., erase and write new text)
5. System should detect the change and trigger an automatic capture

**Expected Outcome**:
- No captures triggered during static period
- One capture triggered after significant change
- Capture is associated with the active session
- Original image preserved and OCR processed

### Scenario 4: Teacher Identity and Gesture Configuration

**Objective**: Verify that a teacher can register identity and configure custom gestures.

**Steps**:
1. Access teacher profile settings
2. Select "Register Facial Identity" → follow prompts to capture sample images
3. System saves facial recognition model (or descriptor)
4. Navigate to gesture configuration
5. Select "Add New Gesture" → perform a gesture (e.g., open palm) → assign command "CAPTURAR"
6. System saves gesture mapping and associates with teacher profile

**Expected Outcome**:
- Teacher identity stored and available for recognition
- Gesture saved and can be triggered to perform the associated command
- System confirms gesture configuration saved

### Scenario 5: Command Redundancy (Gesture vs. Interface)

**Objective**: Verify that commands executable by gesture can also be executed via conventional interface.

**Steps**:
1. Configure a gesture for command "CAPTURAR" (as in Scenario 4)
2. Ensure a session is active
3. Perform the configured gesture → verify manual capture occurs
4. Use interface button labeled "Manual Capture" → verify manual capture occurs
5. Use keyboard shortcut (if configured) → verify manual capture occurs

**Expected Outcome**:
- All three methods (gesture, button, keyboard) trigger a manual capture
- Each capture is associated with the active session
- Original images preserved and OCR processed identically

### Scenario 6: Report Generation

**Objective**: Verify that the system can generate a session report with OCR content and summary.

**Steps**:
1. End an active session that has at least one capture with OCR results
2. Select "Generate Report" for the completed session
3. System compiles report including: teacher, date, duration, capture count, timeline, OCR content, and summary

**Expected Outcome**:
- Report document generated and viewable
- Contains all requested metadata
- OCR content from captures is included and readable
- Summary section provides comprehensible overview of captured content

### Scenario 7: Human Review and Correction

**Objective**: Verify that a teacher can review and correct OCR results, and that corrections persist in future reports.

**Steps**:
1. After a session with OCR results, access review mode for a specific capture
2. Identify an OCR error (e.g., "H3llo" instead of "Hello")
3. Correct the text to the accurate version
4. Save the correction
5. Generate a new report for the same session

**Expected Outcome**:
- Correction saved and associated with the capture
- New report reflects the corrected text, not the original OCR output
- Original image remains unchanged for reference

### Scenario 8: System Robustness to AI Component Failure

**Objective**: Verify that core session functions remain usable even if AI components fail.

**Steps**:
1. Simulate failure of OCR component (e.g., by renaming Tesseract executable)
2. Attempt to start a session and perform manual capture
3. Verify that session starts, capture is saved, and user can continue
4. Note that OCR step is skipped or fails gracefully without blocking session
5. Restore OCR component and verify recovery

**Expected Outcome**:
- Session management and manual capture work without OCR
- System provides appropriate feedback about OCR unavailability
- No data loss or corruption occurs
- When OCR restored, processing resumes normally

### Scenario 9: Privacy and Data Minimization

**Objective**: Verify that the system minimizes unnecessary data collection and stores data locally.

**Steps**:
1. Review data storage locations after performing several sessions
2. Confirm that all data (images, database) is stored under the local `./data/` directory
3. Verify that no data is transmitted externally without explicit consent
4. Check that facial recognition data is stored as descriptors, not raw images (if applicable)

**Expected Outcome**:
- All data stored locally in `./data/capturas/` and `./data/pizzara.db`
- No unexpected network traffic or external storage usage
- Facial data handled per privacy principles (local storage, minimization)

## How to Run These Validations

1. Set up the development environment per prerequisites
2. Clone the repository and navigate to the project root
3. Install dependencies: `pip install -r requirements.txt`
4. Ensure Tesseract OCR is installed and in system PATH
5. Run the application: `python run_pizzara.py` (or equivalent entry point)
6. Follow the steps in each scenario above, marking them as passed/failed
7. Document any issues or unexpected behavior

## Success Criteria for Validation

A validation scenario passes if:
- All steps complete without unexpected errors
- The expected outcome is observed
- Core functionality is not compromised
- Any failures are due to test environment issues, not design flaws

If a scenario fails, document:
- Which step failed
- What was expected vs. what occurred
- Whether it indicates a design issue or environmental problem
- Possible fixes or workarounds

## Notes

- These validations focus on functional correctness, not performance or edge cases
- Performance testing should be done separately with benchmarking tools
- Edge case testing (e.g., poor lighting, occlusions) should extend these scenarios
- The quickstart guide is meant to be run by developers or technical validators
- End-user validation would involve teacher usability testing in real classroom conditions

---
*Validation guide generated as part of Spec-Driven Development process. Keep updated as the system evolves.*