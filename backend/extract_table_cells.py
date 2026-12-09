
import json
from pathlib import Path

import pytesseract
from PIL import Image, ImageOps, ImageEnhance

IMAGE_PATH = Path("debug_ocr/page_3_table_straight.png")
OUTPUT_PATH = Path("page3_cell_review.json")
CELL_DEBUG_DIR = Path("debug_ocr/extracted_cells_v2")

FIELDS = [
    "serial_number",
    "state_ut",
    "individual_claims_received",
    "community_claims_received",
    "total_claims_received",
    "individual_titles_distributed",
    "community_titles_distributed",
    "total_titles_distributed",
    "individual_land_acres",
    "community_land_acres",
    "total_land_acres",
]

# Provisional coordinates for the corrected 4000 x 2300 image.
# Verify these against the image before using the extracted values.
COLUMN_X = [
    35, 235, 720, 1080, 1370, 1660,
    1950, 2250, 2540, 2930, 3350, 3990,
]

# Approximate top and bottom of the data body, including TOTAL.
BODY_TOP = 345
BODY_BOTTOM = 2070
DATA_ROWS = 22

def clean_text(text):
    return " ".join(text.replace("\n", " ").split()).strip()

def main():
    if not IMAGE_PATH.is_file():
        raise FileNotFoundError(
            f"Image not found: {IMAGE_PATH.resolve()}"
        )

    image = Image.open(IMAGE_PATH).convert("L")
    width, height = image.size

    if width != 4000 or height != 2300:
        raise ValueError(
            f"Expected 4000 x 2300 image, got {width} x {height}. "
            "Recheck the table coordinates."
        )

    if len(COLUMN_X) != len(FIELDS) + 1:
        raise ValueError("Column coordinate count does not match fields.")

    CELL_DEBUG_DIR.mkdir(parents=True, exist_ok=True)
    row_height = (BODY_BOTTOM - BODY_TOP) / DATA_ROWS

    result = {
        "source_image": str(IMAGE_PATH),
        "method": "corrected_image_fixed_coordinate_cell_ocr",
        "status": "pending_review",
        "database_imported": False,
        "warning": (
            "Coordinates are provisional. Check cell images and verify "
            "every value against the original PDF before any import."
        ),
        "rows": [],
    }

    numeric_fields = set(FIELDS) - {"state_ut"}

    for row_index in range(DATA_ROWS):
        y_top = round(BODY_TOP + row_index * row_height)
        y_bottom = round(BODY_TOP + (row_index + 1) * row_height)

        cells = {}

        for col_index, field in enumerate(FIELDS):
            x_left = COLUMN_X[col_index]
            x_right = COLUMN_X[col_index + 1]

            # Remove a narrow strip at each cell edge to avoid grid lines.
            pad_x = 5
            pad_y = 4

            box = (
                x_left + pad_x,
                y_top + pad_y,
                x_right - pad_x,
                y_bottom - pad_y,
            )

            crop = image.crop(box)
            crop = ImageOps.autocontrast(crop)
            crop = ImageEnhance.Contrast(crop).enhance(1.25)

            cell_path = (
                CELL_DEBUG_DIR
                / f"row_{row_index + 1:02d}_{field}.png"
            )
            crop.save(cell_path)

            # Enlarge the cell for OCR while preserving its saved original.
            ocr_image = crop.resize(
                (crop.width * 3, crop.height * 3),
                Image.Resampling.LANCZOS,
            )

            config = "--oem 3 --psm 7"
            if field in numeric_fields:
                config += (
                    " -c tessedit_char_whitelist="
                    "0123456789,./ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                )

            text = pytesseract.image_to_string(
                ocr_image,
                lang="eng",
                config=config,
                timeout=60,
            )

            cells[field] = clean_text(text)

        result["rows"].append({
            "row_index": row_index + 1,
            "cells": cells,
            "review_status": "pending_review",
            "database_imported": False,
        })

    OUTPUT_PATH.write_text(
        json.dumps(result, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Review JSON saved: {OUTPUT_PATH.resolve()}")
    print(f"Cell images saved: {CELL_DEBUG_DIR.resolve()}")
    print(f"Rows processed: {len(result['rows'])}")
    print("Status: pending_review")
    print("Database imported: False")

    print("\nFirst three rows:")
    for row in result["rows"][:3]:
        print(json.dumps(row, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
