
import json
import subprocess
from pathlib import Path

INPUT_DIR = Path("debug_ocr/cell_review_preview")
OUTPUT_FILE = Path("debug_ocr/cell_ocr_review.json")

TESSERACT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


def main():
    if not TESSERACT.exists():
        raise FileNotFoundError(
            f"Tesseract not found: {TESSERACT}"
        )

    if not INPUT_DIR.exists():
        raise FileNotFoundError(
            f"Cell image folder not found: {INPUT_DIR.resolve()}"
        )

    image_files = sorted(INPUT_DIR.glob("*.png"))

    if not image_files:
        raise RuntimeError(
            f"No PNG images found in {INPUT_DIR.resolve()}"
        )

    results = []

    for image_path in image_files:
        command = [
            str(TESSERACT),
            str(image_path),
            "stdout",
            "--psm", "7",
            "-l", "eng",
        ]

        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            errors="replace",
        )

        extracted_text = process.stdout.strip()

        results.append({
            "image": image_path.name,
            "extracted_text": extracted_text,
            "review_status": "pending_review",
            "database_imported": False,
            "ocr_error": process.stderr.strip()
            if process.returncode != 0 else None,
        })

        print(f"{image_path.name}: {extracted_text!r}")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"\nReview results saved to: {OUTPUT_FILE.resolve()}")
    print("No database records were changed.")


if __name__ == "__main__":
    main()
