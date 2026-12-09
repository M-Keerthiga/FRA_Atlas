
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np
import pytesseract
from PIL import ImageOps
from pdf2image import convert_from_path
from pytesseract import Output


# Installed Windows application paths
TESSERACT_PATH = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)
POPPLER_PATH = (
    r"C:\Program Files\Poppler\poppler-26.09.0\Library\bin"
)

OCR_DPI = 400

# Backend directory and debug output directory
BACKEND_DIR = Path(__file__).resolve().parents[2]
DEBUG_DIRECTORY = BACKEND_DIR / "debug_ocr"

# PDF page crop boundaries
CROP_LEFT = 0.10
CROP_TOP = 0.12
CROP_RIGHT = 0.97
CROP_BOTTOM = 0.92

# Approximate column boundaries
COLUMN_BOUNDARIES = [
    0.000,
    0.045,
    0.165,
    0.256,
    0.335,
    0.407,
    0.479,
    0.560,
    0.642,
    0.733,
    0.879,
    1.000,
]

FIELD_NAMES = [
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

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


def group_words_into_rows(words):
    """Group OCR words by approximate vertical position."""

    if not words:
        return []

    heights = [
        word["height"]
        for word in words
        if word["height"] > 0
    ]

    if not heights:
        return []

    typical_height = median(heights)
    tolerance = max(10, typical_height * 0.60)

    rows = []

    for word in sorted(
        words,
        key=lambda item: item["center_y"],
    ):
        best_row = None
        best_distance = None

        for row in rows:
            distance = abs(
                word["center_y"] - row["center_y"]
            )

            if distance <= tolerance and (
                best_distance is None
                or distance < best_distance
            ):
                best_row = row
                best_distance = distance

        if best_row is None:
            rows.append({
                "center_y": word["center_y"],
                "words": [word],
            })
        else:
            best_row["words"].append(word)
            best_row["center_y"] = sum(
                item["center_y"]
                for item in best_row["words"]
            ) / len(best_row["words"])

    return sorted(
        rows,
        key=lambda item: item["center_y"],
    )


def assign_words_to_cells(words, image_width):
    """Assign OCR words to approximate horizontal columns."""

    cells = defaultdict(list)

    for word in words:
        center_x = word["x"] + word["width"] / 2
        fraction = center_x / image_width

        for index in range(len(COLUMN_BOUNDARIES) - 1):
            left = COLUMN_BOUNDARIES[index]
            right = COLUMN_BOUNDARIES[index + 1]

            if left <= fraction < right:
                cells[index].append(word)
                break

    result = {}

    for index, field_name in enumerate(FIELD_NAMES):
        ordered_words = sorted(
            cells[index],
            key=lambda item: item["x"],
        )

        result[field_name] = " ".join(
            word["text"] for word in ordered_words
        ).strip()

    return result


def extract_table_page(pdf_path, page_number=3):
    """Compatibility entry point for the existing test script."""

    return extract_table_from_pdf(
        pdf_path,
        page_number=page_number,
    )


def extract_table_from_pdf(pdf_path, page_number=3):
    """Render a PDF page, crop its table, and extract OCR text."""

    pdf_path = Path(pdf_path).expanduser().resolve()

    if not pdf_path.is_file():
        raise FileNotFoundError(
            f"PDF not found: {pdf_path}"
        )

    if not Path(TESSERACT_PATH).is_file():
        raise FileNotFoundError(
            f"Tesseract executable not found: {TESSERACT_PATH}"
        )

    if not Path(POPPLER_PATH).is_dir():
        raise FileNotFoundError(
            f"Poppler directory not found: {POPPLER_PATH}"
        )

    if page_number < 1:
        raise ValueError(
            "Page number must be 1 or greater."
        )

    DEBUG_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    pages = convert_from_path(
        str(pdf_path),
        dpi=OCR_DPI,
        first_page=page_number,
        last_page=page_number,
        poppler_path=POPPLER_PATH,
    )

    if not pages:
        raise RuntimeError(
            f"Could not render PDF page {page_number}."
        )

    page_image = ImageOps.autocontrast(
        pages[0].convert("L")
    )

    width, height = page_image.size

    crop_box = (
        int(width * CROP_LEFT),
        int(height * CROP_TOP),
        int(width * CROP_RIGHT),
        int(height * CROP_BOTTOM),
    )

    table_image = page_image.crop(crop_box)

    crop_path = (
        DEBUG_DIRECTORY
        / f"page_{page_number}_table_crop.png"
    ).resolve()

    # Save using an explicitly opened binary file.
    # This also helps expose filesystem permission errors.
    try:
        with crop_path.open("wb") as image_file:
            table_image.save(
                image_file,
                format="PNG",
            )
    except OSError as exc:
        raise OSError(
            f"Could not save OCR crop image: {crop_path}\n"
            "Check folder access and Windows security settings.\n"
            f"Original error: {exc}"
        ) from exc

    print(f"Crop image saved: {crop_path}")

    # Sparse-text OCR mode
    ocr_config = "--oem 3 --psm 11"

    data = pytesseract.image_to_data(
        np.array(table_image),
        lang="eng",
        config=ocr_config,
        output_type=Output.DICT,
        timeout=180,
    )

    words = []

    for index, text in enumerate(data["text"]):
        text = text.strip()

        try:
            confidence = float(data["conf"][index])
        except (ValueError, TypeError):
            confidence = -1

        if not text or confidence < 0:
            continue

        x = int(data["left"][index])
        y = int(data["top"][index])
        word_width = int(data["width"][index])
        word_height = int(data["height"][index])

        words.append({
            "text": text,
            "x": x,
            "y": y,
            "width": word_width,
            "height": word_height,
            "center_y": y + word_height / 2,
            "confidence": confidence,
        })

    grouped_rows = group_words_into_rows(words)
    extracted_rows = []

    for row_index, row in enumerate(
        grouped_rows,
        start=1,
    ):
        row_words = row["words"]

        cells = assign_words_to_cells(
            row_words,
            table_image.width,
        )

        average_confidence = (
            round(
                sum(
                    word["confidence"]
                    for word in row_words
                ) / len(row_words),
                2,
            )
            if row_words
            else 0
        )

        extracted_rows.append({
            "row_index": row_index,
            "y_position": round(
                row["center_y"],
                2,
            ),
            "cells": cells,
            "average_ocr_confidence": average_confidence,
            "review_status": "pending_review",
        })

    return {
        "page_number": page_number,
        "source_pdf": str(pdf_path),
        "table_image": str(crop_path),
        "ocr_mode": ocr_config,
        "columns": FIELD_NAMES,
        "rows_detected": len(extracted_rows),
        "rows": extracted_rows,
        "review_status": "pending_review",
        "database_imported": False,
        "warning": (
            "OCR output is unverified. Column boundaries and "
            "row grouping are approximate. Verify every value "
            "against the original PDF. No database import "
            "was performed."
        ),
    }


if __name__ == "__main__":
    pdf_path = input(
        "Enter PDF path: "
    ).strip().strip('"')

    result = extract_table_page(
        pdf_path,
        page_number=3,
    )

    output_path = (
        BACKEND_DIR / "page3_table_review.json"
    )

    output_path.write_text(
        json.dumps(
            result,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print(f"\nOutput saved to: {output_path}")
    print(f"Rows detected: {result['rows_detected']}")
    print(f"Crop image: {result['table_image']}")
    print(f"Review status: {result['review_status']}")
    print(f"Database imported: {result['database_imported']}")

    print("\nFirst five detected rows:")

    for row in result["rows"][:5]:
        print(json.dumps(
            row,
            ensure_ascii=False,
            indent=2,
        ))
