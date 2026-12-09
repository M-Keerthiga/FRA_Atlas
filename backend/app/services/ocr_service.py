from __future__ import annotations

import io
import os
import re
import uuid
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytesseract
from docx import Document as DocxDocument
from langdetect import detect
from PIL import Image

from app.config import BACKEND_DIR, settings
from app.services.ai_service import ollama_service
from app.services.document_extraction import extract_pdf

TESSERACT_PATH = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
if TESSERACT_PATH.exists():
    pytesseract.pytesseract.tesseract_cmd = str(TESSERACT_PATH)

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".docx"}
MAX_UPLOAD_BYTES = 25 * 1024 * 1024

SCRIPT_LANG_MAP = [
    (re.compile(r"[\u0900-\u097F]"), "hi"),  # Devanagari (hi/mr)
    (re.compile(r"[\u0B00-\u0B7F]"), "or"),  # Odia
    (re.compile(r"[\u0B80-\u0BFF]"), "ta"),  # Tamil
    (re.compile(r"[\u0C00-\u0C7F]"), "te"),  # Telugu
    (re.compile(r"[\u0D00-\u0D7F]"), "ml"),  # Malayalam
    (re.compile(r"[\u0C80-\u0CFF]"), "kn"),  # Kannada
    (re.compile(r"[\u0980-\u09FF]"), "bn"),  # Bengali / Assamese
    (re.compile(r"[\u0A80-\u0AFF]"), "gu"),  # Gujarati
    (re.compile(r"[\u0A00-\u0A7F]"), "pa"),  # Gurmukhi Punjabi
]

ISO_TO_TESSERACT = {
    "en": "eng",
    "hi": "hin",
    "or": "ori",
    "od": "ori",
    "ta": "tam",
    "te": "tel",
    "ml": "mal",
    "kn": "kan",
    "bn": "ben",
    "mr": "mar",
    "gu": "guj",
    "pa": "pan",
    "as": "asm",
}


def get_upload_dir() -> Path:
    up = Path(settings.upload_dir)
    if not up.is_absolute():
        up = BACKEND_DIR / up
    up.mkdir(parents=True, exist_ok=True)
    return up


def save_uploaded_file(filename: str, content: bytes) -> tuple[str, Path, str]:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file extension '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}")
    if len(content) == 0:
        raise ValueError("Uploaded file is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise ValueError("Uploaded file exceeds 25 MB limit.")

    safe_name = f"{uuid.uuid4().hex}_{re.sub(r'[^a-zA-Z0-9._-]', '_', Path(filename).name)}"
    dest = get_upload_dir() / safe_name
    dest.write_bytes(content)
    return safe_name, dest, ext.lstrip(".")


def detect_script_and_language(text: str) -> str:
    if not text or not text.strip():
        return "en"
    for pattern, lang in SCRIPT_LANG_MAP:
        if pattern.search(text):
            return lang
    try:
        detected = detect(text[:2000])
        return detected or "en"
    except Exception:
        return "en"


def preprocess_image_for_ocr(pil_image: Image.Image) -> Image.Image:
    """OpenCV upscaling, CLAHE contrast normalization, denoising, deskewing, and Otsu thresholding."""
    rgb = np.array(pil_image.convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

    # Upscale small images for cleaner character recognition
    h, w = gray.shape
    if max(h, w) < 1200:
        gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    denoised = cv2.bilateralFilter(enhanced, 5, 50, 50)
    _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # Light deskewing if scanned text block is tilted between 0.5 and 15 degrees
    coords = np.column_stack(np.where(thresh == 0))
    if len(coords) > 200:
        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        if 0.5 < abs(angle) < 15.0:
            (th, tw) = thresh.shape[:2]
            center = (tw // 2, th // 2)
            mat = cv2.getRotationMatrix2D(center, angle, 1.0)
            thresh = cv2.warpAffine(thresh, mat, (tw, th), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    return Image.fromarray(thresh)


def ocr_pil_image(pil_image: Image.Image, lang_hint: str | None = None) -> tuple[str, float, list[str]]:
    warnings: list[str] = []
    raw_langs = lang_hint or settings.ocr_languages or "eng"
    normalized_parts = [ISO_TO_TESSERACT.get(part.strip().lower(), part.strip()) for part in raw_langs.split("+") if part.strip()]
    # Verify installed tesseract langs and fall back cleanly to installed ones
    try:
        available = set(pytesseract.get_languages(config=""))
        req = [part for part in normalized_parts if part in available]
        if not req:
            req = ["eng"] if "eng" in available else list(available)[:1]
        active_lang = "+".join(req)
    except Exception:
        active_lang = "eng"
        warnings.append("Could not query installed Tesseract languages; defaulted to 'eng'.")

    processed = preprocess_image_for_ocr(pil_image)
    text_raw = pytesseract.image_to_string(processed, lang=active_lang, config="--psm 6")
    data = pytesseract.image_to_data(processed, lang=active_lang, config="--psm 6", output_type=pytesseract.Output.DICT)
    confs = [float(c) for c in data.get("conf", []) if str(c).strip() not in ("", "-1")]
    mean_conf = round(sum(confs) / len(confs), 2) if confs else (80.0 if text_raw.strip() else 0.0)
    return text_raw.strip(), mean_conf, warnings


def parse_fra_form_fields(text: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """
    Deterministic pattern extractor for FRA Form-A (IFR), Form-B (CR), Form-C (CFR) documents
    returning both extracted fields and page/snippet provenance.
    """
    fields: dict[str, Any] = {}
    provenance: dict[str, Any] = {}

    def _capture(key: str, patterns: list[str], cast_float: bool = False) -> None:
        for pat in patterns:
            m = re.search(pat, text, re.IGNORECASE | re.MULTILINE)
            if m:
                val = m.group(1).strip(" :.-_\t\r\n")
                if not val:
                    continue
                if cast_float:
                    num_m = re.search(r"\d+(?:\.\d+)?", val)
                    if num_m:
                        fields[key] = float(num_m.group(0))
                        provenance[key] = {"snippet": m.group(0).strip()}
                        return
                else:
                    fields[key] = val
                    provenance[key] = {"snippet": m.group(0).strip()}
                    return

    # Claim Type detection
    upper = text.upper()
    if "FORM-A" in upper or "FORM - A" in upper or "INDIVIDUAL FOREST" in upper or re.search(r"\bIFR\b", upper):
        fields["claim_type"] = "IFR"
    elif "FORM-C" in upper or "FORM - C" in upper or "COMMUNITY FOREST RESOURCE" in upper or re.search(r"\bCFR\b", upper):
        fields["claim_type"] = "CFR"
    elif "FORM-B" in upper or "FORM - B" in upper or "COMMUNITY RIGHT" in upper:
        fields["claim_type"] = "CR"

    _capture("applicant_name", [
        r"(?:Name of the Claimant(?:\(s\))?|Applicant Name|Claimant Name)\s*[:\-]\s*([^\n]+)",
        r"(?:1\.\s*Name of Claimant)\s*[:\-]?\s*([^\n]+)",
    ])
    _capture("spouse_name", [r"(?:Name of Spouse|Spouse Name)\s*[:\-]\s*([^\n]+)"])
    _capture("father_or_mother_name", [r"(?:Name of Father\s*/?\s*Mother|Father/Mother Name|Father's Name)\s*[:\-]\s*([^\n]+)"])
    _capture("village_name", [r"(?:Village(?:\s*/\s*Hamlet)?|Revenue Village)\s*[:\-]\s*([^\n]+)"])
    _capture("gram_panchayat_name", [r"(?:Gram Panchayat|G\.P\.?)\s*[:\-]\s*([^\n]+)"])
    _capture("block_name", [r"(?:Tehsil\s*/?\s*Taluka|Block|Tehsil)\s*[:\-]\s*([^\n]+)"])
    _capture("district_name", [r"(?:District)\s*[:\-]\s*([^\n]+)"])
    _capture("state_name", [r"(?:State)\s*[:\-]\s*([^\n]+)"])
    _capture("survey_number", [r"(?:Survey No\.?|Khasra No\.?|Plot No\.?)\s*[:\-]\s*([^\n]+)"])
    _capture("compartment_number", [r"(?:Compartment No\.?|Forest Block)\s*[:\-]\s*([^\n]+)"])
    _capture("land_area_claimed_ha", [r"(?:Total Area Claimed|Extent of Forest Land|Area Claimed(?:\s*\(ha\))?)\s*[:\-]\s*([^\n]+)"], cast_float=True)
    _capture("area_habitation_ha", [r"(?:For Habitation|Habitation Area)\s*[:\-]\s*([^\n]+)"], cast_float=True)
    _capture("area_cultivation_ha", [r"(?:For Self-Cultivation|Cultivation Area)\s*[:\-]\s*([^\n]+)"], cast_float=True)

    if re.search(r"Scheduled Tribe|\bFDST\b|\bST\b", text, re.IGNORECASE):
        fields["claimant_category"] = "FDST"
    elif re.search(r"PVTG|Particularly Vulnerable", text, re.IGNORECASE):
        fields["claimant_category"] = "PVTG"
    elif re.search(r"Other Traditional Forest Dweller|\bOTFD\b|three generations|75 years", text, re.IGNORECASE):
        fields["claimant_category"] = "OTFD"

    if re.search(r"prior to 13(?:\.|th)? Dec(?:ember)?\s*2005|before 13\.12\.2005|2005-12-13", text, re.IGNORECASE):
        fields["occupied_before_cutoff"] = True

    fields["provenance"] = provenance
    return fields, provenance


def process_uploaded_document(
    content: bytes,
    filename: str,
    ext: str,
    target_language: str = "en",
    use_ai_refinement: bool = True,
) -> dict[str, Any]:
    """Run full document ingestion, OCR/text extraction, language detection, optional translation, and field parsing."""
    warnings: list[str] = []
    pages_data: list[dict[str, Any]] = []
    combined_text = ""
    confidence: float | None = None
    ocr_engine = "tesseract"

    if ext == "pdf":
        pdf_res = extract_pdf(content)
        combined_text = pdf_res.get("full_text", "")
        pages_data = pdf_res.get("pages", [])
        warnings.extend(pdf_res.get("warnings", []))
        confs = [p["confidence"] for p in pages_data if p.get("confidence") is not None]
        confidence = round(sum(confs) / len(confs), 2) if confs else (95.0 if combined_text.strip() else 0.0)
        ocr_engine = "pdfplumber+pytesseract"
        page_count = pdf_res.get("page_count", len(pages_data))

    elif ext in ("png", "jpg", "jpeg", "tif", "tiff"):
        img = Image.open(io.BytesIO(content))
        txt, conf, w = ocr_pil_image(img)
        warnings.extend(w)
        combined_text = txt
        confidence = conf
        page_count = 1
        pages_data = [{"page_number": 1, "method": "ocr_preprocessed", "confidence": conf, "text": txt}]
        ocr_engine = "opencv+pytesseract"

    elif ext == "docx":
        doc = DocxDocument(io.BytesIO(content))
        paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for tbl in doc.tables:
            for row in tbl.rows:
                paras.append(" | ".join(c.text.strip() for c in row.cells))
        combined_text = "\n".join(paras)
        confidence = 96.0 if combined_text.strip() else 0.0
        page_count = 1
        pages_data = [{"page_number": 1, "method": "python-docx", "confidence": confidence, "text": combined_text}]
        ocr_engine = "python-docx"

    else:
        raise ValueError(f"Unsupported file format: {ext}")

    detected_lang = detect_script_and_language(combined_text)
    fields, _ = parse_fra_form_fields(combined_text)

    if use_ai_refinement and combined_text.strip():
        ai_res = ollama_service.extract_structured_claim_json(combined_text, detected_lang)
        ai_fields = ai_res.get("fields") or {}
        for k, v in ai_fields.items():
            if v is not None and k not in fields:
                fields[k] = v

    translated_text = combined_text
    if target_language and detected_lang != target_language and combined_text.strip():
        tr = ollama_service.translate_text(combined_text, source_lang=detected_lang, target_lang=target_language)
        translated_text = tr["translated_text"]

    requires_manual = (confidence is not None and confidence < 75.0) or not combined_text.strip()
    if requires_manual:
        warnings.append("OCR confidence below 75% or empty extract; flagged for manual officer review.")

    ocr_status = "requires_manual_verification" if requires_manual else "extraction_completed"

    return {
        "page_count": page_count,
        "detected_language": detected_lang,
        "ocr_engine": ocr_engine,
        "ocr_status": ocr_status,
        "extraction_confidence": confidence,
        "extracted_text": combined_text,
        "translated_text": translated_text if target_language != detected_lang else None,
        "target_language": target_language,
        "extracted_fields": fields,
        "pages": pages_data,
        "warnings": warnings,
    }
