#!/usr/bin/env python3
"""OCR Benchmark Script for Pizzara.

Measures OCR processing time per image. Target: < 2 seconds per image (SC-001).

Usage:
    python scripts/benchmark_ocr.py [--image path] [--iterations N]
"""
import sys
import time
import argparse
import statistics
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def check_tesseract():
    """Verify Tesseract is available."""
    try:
        import pytesseract
        version = pytesseract.get_tesseract_version()
        print(f"Tesseract version: {version}")
        return True
    except Exception as e:
        print(f"[ERROR] Tesseract not available: {e}")
        return False


def create_test_image(text: str = "Hello World 123") -> str:
    """Create a test image with text."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new("RGB", (800, 200), "white")
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.load_default()
        except Exception:
            font = None
        draw.text((50, 80), text, fill="black", font=font)
        path = "/tmp/pizzara_benchmark.png"
        img.save(path)
        return path
    except Exception as e:
        print(f"[ERROR] Could not create test image: {e}")
        return ""


def benchmark_ocr(image_path: str, iterations: int = 10) -> dict:
    """Run OCR benchmark on an image."""
    import cv2
    import numpy as np
    import pytesseract

    times = []
    results = []

    for i in range(iterations):
        img = cv2.imread(image_path)
        if img is None:
            print(f"[ERROR] Could not load image: {image_path}")
            return {}

        start = time.perf_counter()
        data = pytesseract.image_to_string(img, lang="spa+eng")
        elapsed = time.perf_counter() - start
        times.append(elapsed)
        results.append(data.strip())

    return {
        "iterations": iterations,
        "mean": statistics.mean(times),
        "median": statistics.median(times),
        "stdev": statistics.stdev(times) if len(times) > 1 else 0,
        "min": min(times),
        "max": max(times),
        "target": 2.0,  # seconds
        "passed": statistics.mean(times) < 2.0,
    }


def main():
    parser = argparse.ArgumentParser(description="OCR Benchmark")
    parser.add_argument("--image", default="/tmp/pizzara_benchmark.png", help="Image path")
    parser.add_argument("--iterations", type=int, default=10, help="Number of iterations")
    args = parser.parse_args()

    print("=== Pizzara OCR Benchmark ===\n")

    if not check_tesseract():
        print("\n[FAIL] Tesseract OCR is required for benchmarking")
        sys.exit(1)

    # Create test image if needed
    if not Path(args.image).exists():
        print(f"Creating test image at {args.image}")
        args.image = create_test_image()
        if not args.image:
            sys.exit(1)

    print(f"\nImage: {args.image}")
    print(f"Iterations: {args.iterations}\n")

    result = benchmark_ocr(args.image, args.iterations)

    print(f"Results:")
    print(f"  Mean:   {result['mean']:.3f}s")
    print(f"  Median: {result['median']:.3f}s")
    print(f"  StdDev: {result['stdev']:.3f}s")
    print(f"  Min:    {result['min']:.3f}s")
    print(f"  Max:    {result['max']:.3f}s")
    print(f"  Target: {result['target']:.1f}s")

    if result["passed"]:
        print(f"\n[PASS] Mean processing time {result['mean']:.3f}s < {result['target']}s target")
    else:
        print(f"\n[FAIL] Mean processing time {result['mean']:.3f}s >= {result['target']}s target")

    sys.exit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
