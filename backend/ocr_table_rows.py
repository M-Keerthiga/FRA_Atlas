
import json
import subprocess
from pathlib import Path

import cv2

FOLDER = Path("debug_ocr")
IMAGE_PATH = FOLDER / "page_3_table_straight.png"
OUTPUT_DIR = FOLDER / "row_ocr"
OUTPUT_FILE = FOLDER / "row_ocr_review.json"

TESSERACT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")

# Use the horizontal coordinates detected from the table image.
Y_POSITIONS = [
    59, 226, 309, 390, 472, 555, 638, 720, 803, 885,
    967, 1050, 1131, 1213, 1294, 1374, 1455, 1538,
    1619, 1700, 1783, 1864, 1946, 2028, 2109, 2190,
]

def main():
    image = cv2.imread(str(IMAGE_PATH), cv2.IMREAD_GRAYSCALE)

    if image is None:
        raise FileNotFoundError(f"Cannot read {IMAGE_PATH.resolve()}")

    if not TESSERACT.exists():
        raise FileNotFoundError(f"Tesseract not found: {TESSERACT}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    results = []

    # Process rows separately, retaining all columns in each crop.
    for row_index in range(3, 25):
        y1 = Y_POSITIONS[row_index]
        y2 = Y_POSITIONS[row_index + 1]

        row = image[y1:y2, :]

        # Enlarge the complete row without removing any columns.
        row = cv2.resize(
            row, None, fx=2, fy=2,
            interpolation=cv2.INTER_CUBIC,
        )

        row_path = OUTPUT_DIR / f"row_{row_index:02d}.png"
        cv2.imwrite(str(row_path), row)

        process = subprocess.run(
            [
                str(TESSERACT),
                str(row_path),
                "stdout",
                "--psm", "7",
                "-l", "eng",
        ],
            capture_output=True,
            text=True,
            errors="replace",
        )

        results.append({
            "row_index": row_index,
            "image": row_path.name,
            "ocr_text": process.stdout.strip(),
            "review_status": "pending_review",
            "database_imported": False,
        })

        print(f"Row {row_index}: {process.stdout.strip()}")

    OUTPUT_FILE.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"\nReview JSON: {OUTPUT_FILE.resolve()}")
    print(f"Row images: {OUTPUT_DIR.resolve()}")
    print("No database records were changed.")

if __name__ == "__main__":
    main()
