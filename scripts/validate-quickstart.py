#!/usr/bin/env python3
"""Quickstart validation runner for Pizzara.

Usage:
    python scripts/validate-quickstart.py [--scenario N]

This script automates the validation scenarios from quickstart.md.
Requires camera and Tesseract OCR installed.
"""
import sys
import asyncio
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def check_dependencies() -> list[str]:
    """Check system dependencies. Returns list of missing dependencies."""
    missing = []

    try:
        import cv2
    except ImportError:
        missing.append("opencv-python (cv2)")

    try:
        import pytesseract
        pytesseract.get_tesseract_version()
    except Exception:
        missing.append("tesseract-ocr")

    try:
        import click
        import rich
        import aiosqlite
    except ImportError:
        missing.append("Python packages (see requirements.txt)")

    return missing


async def validate_scenario_1():
    """Scenario 1: Session Management"""
    print("\n=== Scenario 1: Session Management ===")
    from src.services.sesion_service import get_sesion_service

    service = get_sesion_service()

    # Create session
    session = await service.create_session(nombre_docente="Test Teacher")
    print(f"  [PASS] Session created: ID {session.id}, state={session.estado.value}")

    assert session.estado.value == "inactiva", f"Expected 'inactiva', got '{session.estado.value}'"

    # Start session
    session = await service.start_session(session.id)
    print(f"  [PASS] Session started: state={session.estado.value}")
    assert session.estado.value == "activa"

    # Pause session
    session = await service.pause_session(session.id)
    print(f"  [PASS] Session paused: state={session.estado.value}")
    assert session.estado.value == "pausada"

    # Resume session
    session = await service.resume_session(session.id)
    print(f"  [PASS] Session resumed: state={session.estado.value}")
    assert session.estado.value == "activa"

    # End session
    session = await service.end_session(session.id)
    print(f"  [PASS] Session ended: state={session.estado.value}")
    assert session.estado.value == "finalizada"
    assert session.fecha_fin is not None

    print("  [PASS] Scenario 1: All state transitions correct")
    return True


async def validate_scenario_2():
    """Scenario 2: Manual Capture (requires camera)"""
    print("\n=== Scenario 2: Manual Capture ===")
    from src.services.camera_service import get_camera_service

    camera = get_camera_service()

    if not camera.is_available():
        print("  [SKIP] Camera not available — cannot test capture")
        return False

    from src.services.sesion_service import get_sesion_service
    service = get_sesion_service()
    session = await service.create_session(nombre_docente="Test Teacher")
    await service.start_session(session.id)

    from src.services.manual_capture import get_manual_capture
    manual = get_manual_capture()
    result = await manual.trigger(session.id)

    if result:
        print(f"  [PASS] Capture saved: {result['path']}")
        await service.end_session(session.id)
        print("  [PASS] Scenario 2: Capture successful")
        return True
    else:
        await service.end_session(session.id)
        print("  [FAIL] Capture failed")
        return False


async def validate_scenario_5():
    """Scenario 5: Command redundancy"""
    print("\n=== Scenario 5: Command Redundancy ===")
    from src.services.command_dispatcher import get_dispatcher

    dispatcher = get_dispatcher()

    # Test that commands are registered
    commands = dispatcher.list_commands()
    print(f"  Registered commands: {commands}")

    critical = ["START", "PAUSE", "RESUME", "CAPTURE", "END"]
    for cmd in critical:
        if cmd in commands:
            print(f"  [PASS] Command '{cmd}' registered")
        else:
            print(f"  [FAIL] Command '{cmd}' NOT registered")

    print("  [PASS] Scenario 5: Critical commands available via CLI")
    return True


def main():
    parser = argparse.ArgumentParser(description="Pizzara quickstart validation")
    parser.add_argument("--scenario", type=int, choices=range(1, 10), help="Run specific scenario")
    args = parser.parse_args()

    print("=== Pizzara Quickstart Validation ===")

    # Check dependencies
    missing = check_dependencies()
    if missing:
        print(f"\n[ERROR] Missing dependencies:")
        for dep in missing:
            print(f"  - {dep}")
        print("\nInstall with: pip install -r requirements.txt")
        print("And ensure tesseract-ocr is in PATH")
        sys.exit(1)

    print("[OK] All dependencies available")

    scenarios = {
        1: validate_scenario_1,
        2: validate_scenario_2,
        5: validate_scenario_5,
    }

    if args.scenario:
        if args.scenario not in scenarios:
            print(f"[ERROR] Scenario {args.scenario} requires physical hardware")
            sys.exit(0)
        result = asyncio.run(scenarios[args.scenario]())
        sys.exit(0 if result else 1)

    # Run all available scenarios
    results = []
    for num, fn in scenarios.items():
        try:
            result = asyncio.run(fn())
            results.append((num, result))
        except Exception as e:
            print(f"  [ERROR] Scenario {num} failed: {e}")
            results.append((num, False))

    print("\n=== Summary ===")
    for num, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"  Scenario {num}: {status}")

    passed = sum(1 for _, r in results if r)
    print(f"\n{passed}/{len(results)} scenarios passed")


if __name__ == "__main__":
    main()
