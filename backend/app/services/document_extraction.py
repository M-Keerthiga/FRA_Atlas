
import os
import shutil
from io import BytesIO
from typing import Any

import pdfplumber
import pytesseract
from pdf2image import convert_from_bytes
from PIL import Image, ImageOps

MAX_PDF_PAGES = 100
OCR_DPI = 300
MIN_OCR_CONFIDENCE = 75

# Override this through an environment variable when needed.
# Examples: eng, tam, hin, tel, mal, kan, eng+tam
OCR_LANGUAGES = os.getenv("FRA_OCR_LANGUAGES", "eng")

TESSERACT_PATH = shutil.which("tesseract") or (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

POPPLER_PATH = (
    r"C:\Program Files\Poppler\poppler-26.09.0\Library\bin"
)

if os.path.isfile(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


def preprocess_image(image: Image.Image) -> Image.Image:
    """Improve scanned page contrast before OCR."""
    image = image.convert("L")
    image = ImageOps.autocontrast(image)
    return image


def extract_pdf(content: bytes) -> dict[str, Any]:
    """Extract PDF text and tables; OCR scanned pages for human review."""

    pages = []
    warnings = []
    full_text_parts = []

    try:
        with pdfplumber.open(BytesIO(content)) as pdf:
            if not pdf.pages:
                raise ValueError("The PDF contains no pages.")

            if len(pdf.pages) > MAX_PDF_PAGES:
                raise ValueError(
                    f"PDF exceeds the {MAX_PDF_PAGES}-page limit."
                )

            for page_number, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                tables = []
                method = "pdfplumber"
                ocr_confidence = None

                # Attempt normal table extraction first.
                try:
                    tables = [
                        table
                        for table in page.extract_tables()
                        if table
                    ]
                except Exception as exc:
                    warnings.append(
                        f"Table extraction failed on page {page_number}: "
                        f"{exc}"
                    )

                # OCR pages with no selectable text.
                # OCR output is not verified data.
                if not text.strip():
                    try:
                        images = convert_from_bytes(
                            content,
                            first_page=page_number,
                            last_page=page_number,
                            dpi=OCR_DPI,
                            poppler_path=POPPLER_PATH,
                        )

                        if images:
                            image = preprocess_image(images[0])

                            # Get word-level confidence scores.
                            ocr_data = pytesseract.image_to_data(
                                image,
                                lang=OCR_LANGUAGES,
                                config="--psm 6",
                                output_type=pytesseract.Output.DICT,
                                timeout=90,
                            )

                            # Extract OCR text.
                            text = pytesseract.image_to_string(
                                image,
                                lang=OCR_LANGUAGES,
                                config="--psm 6",
                                timeout=90,
                            )

                            # Ignore empty words and invalid confidence
                            # values such as -1.
                            confidences = []

                            for conf, word in zip(
                                ocr_data["conf"],
                                ocr_data["text"],
                            ):
                                if not word.strip():
                                    continue

                                try:
                                    confidence = float(conf)
                                except (TypeError, ValueError):
                                    continue

                                if confidence >= 0:
                                    confidences.append(confidence)

                            if confidences:
                                ocr_confidence = round(
                                    sum(confidences) / len(confidences),
                                    2,
                                )

                            method = "tesseract_ocr"

                    except Exception as exc:
                        warnings.append(
                            f"OCR failed on page {page_number}: {exc}"
                        )

                # Warn if the page produced no readable output.
                if not text.strip() and not tables:
                    warnings.append(
                        f"Page {page_number} produced no readable text "
                        "or detectable tables."
                    )

                # Warn when OCR confidence is low or unavailable.
                if method == "tesseract_ocr":
                    if ocr_confidence is None:
                        warnings.append(
                            f"Page {page_number}: OCR confidence "
                            "unavailable; manual review required."
                        )
                    elif ocr_confidence < MIN_OCR_CONFIDENCE:
                        warnings.append(
                            f"Page {page_number}: low OCR confidence "
                            f"({ocr_confidence}); manual review required."
                        )

                full_text_parts.append(text)

                pages.append({
                    "page_number": page_number,
                    "text": text,
                    "tables": tables,
                    "has_extractable_text": bool(text.strip()),
                    "extraction_method": method,
                    "ocr_confidence": ocr_confidence,
                    "review_status": "pending_review",
                })

    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(
            "The file could not be read as a valid PDF."
        ) from exc

    return {
        "document_type": "pdf",
        "page_count": len(pages),
        "extraction_method": "pdfplumber_with_tesseract_ocr",
        "ocr_language": OCR_LANGUAGES,
        "full_text": "\n\n".join(full_text_parts),
        "pages": pages,
        "warnings": warnings,
        "review_status": "pending_review",
        "database_imported": False,
    }
