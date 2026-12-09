
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np

INPUT_DIR = Path("debug_ocr/cell_review_preview")
OUTPUT_DIR = Path("debug_ocr/ocr_preprocessed")
RESULT_FILE = Path("debug_ocr/cell_ocr_review_v2.json")

TESSERACT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


def preprocess(image_path):
    image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)

    if image is None:
        raise RuntimeError(f"Cannot read image: {image_path}")

    # Enlarge the image to improve digit recognition.
    image = cv2.resize(
        image,
        None,
        fx=3,
        fy=3,
        interpolation=cv2.INTER_CUBIC,
    )

    # Improve contrast and convert dark characters to white pixels.
    image = cv2.GaussianBlur(image, (3, 3), 0)
    _, binary = cv2.threshold(
        image,
        0,
        255,
        cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU,
    )

    # Remove long horizontal borders while retaining most characters.
    width = binary.shape[1]
    kernel_width = max(30, width // 2)
    horizontal_kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT,
        (kernel_width, 1),
    )
    horizontal_lines = cv2.morphologyEx(
        binary,
        cv2.MORPH_OPEN,
        horizontal_kernel,
    )

    cleaned = cv2.subtract(binary, horizontal_lines)

    # Tesseract works better with black text on a white background.
    return cv2.bitwise_not(cleaned)


def run_tesseract(image_path, psm):
    result = subprocess.run(
        [
            str(TESSERACT),
            str(image_path),
            "stdout",
            "--psm",
            str(psm),
            "-l",
            "eng",
        ],
        capture_output=True,
        text=True,
        errors="replace",
    )

    if result.returncode != 0:
        return "", result.stderr.strip()

    return result.stdout.strip(), None


def main():
    if not TESSERACT.exists():
        raise FileNotFoundError(f"Tesseract not found: {TESSERACT}")

    if not INPUT_DIR.exists():
        raise FileNotFoundError(f"Input folder not found: {INPUT_DIR}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    results = []

    for image_path in sorted(INPUT_DIR.glob("*.png")):
        processed = preprocess(image_path)
        processed_path = OUTPUT_DIR / image_path.name

        if not cv2.imwrite(str(processed_path), processed):
            raise RuntimeError(f"Could not save {processed_path}")

        candidates = []

        for psm in (7, 8, 13):
            text, error = run_tesseract(processed_path, psm)
            candidates.append({
                "psm": psm,
                "text": text,
                "error": error,
            })

        record = {
            "image": image_path.name,
            "candidates": candidates,
            "review_status": "pending_review",
            "database_imported": False,
        }
        results.append(record)

        print(f"\n{image_path.name}")
        for candidate in candidates:
            print(f"  PSM {candidate['psm']}: {candidate['text']!r}")

    RESULT_FILE.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"\nPreprocessed images: {OUTPUT_DIR.resolve()}")
    print(f"OCR review file: {RESULT_FILE.resolve()}")
    print("No database records were changed.")


if __name__ == "__main__":
    main()
