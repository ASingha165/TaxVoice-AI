"""Form 16 PDF text extraction with PyMuPDF and optional OCR fallback."""

import os
import re
import tempfile
import uuid
from typing import Any

import pymupdf  # PyMuPDF

MAX_UPLOAD_BYTES = 4 * 1024 * 1024  # 4 MB limit (safely under Vercel 4.5 MB body limit)


def mask_pan(pan: str) -> str:
    """Mask a 10-character Indian PAN, preserving only prefix and suffix."""
    cleaned = pan.strip().upper()
    if len(cleaned) == 10:
        return f"{cleaned[:5]}****{cleaned[-1]}"
    return "ABCDE****F"


def _parse_amount(raw: str) -> float | None:
    digits = re.sub(r"[^\d.]", "", raw)
    if not digits:
        return None
    try:
        return float(digits)
    except ValueError:
        return None


def _extract_amount_near(text: str, patterns: list[str]) -> float | None:
    for pat in patterns:
        match = re.search(pat, text, flags=re.IGNORECASE)
        if match:
            val = _parse_amount(match.group(1))
            if val is not None:
                return val
    return None


def _try_ocr_page(page: pymupdf.Page) -> tuple[str, bool]:
    """Attempt OCR on a rendered PDF page when pytesseract and Tesseract exist."""
    try:
        import io
        from PIL import Image
        import pytesseract
    except ImportError:
        return "", False

    try:
        pix = page.get_pixmap(dpi=200)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        text = pytesseract.image_to_string(img)
        return text, True
    except Exception:
        return "", False


def extract_form16_from_bytes(file_bytes: bytes, filename: str) -> dict[str, Any]:
    """Extract structured income and TDS fields from an uploaded Form 16 PDF.

    Writes bytes to a temporary file for PyMuPDF parsing and guarantees cleanup.
    """
    if not filename.lower().endswith(".pdf"):
        raise ValueError("Only PDF files (.pdf) are supported.")
    if len(file_bytes) == 0:
        raise ValueError("Uploaded PDF file is empty.")
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise OverflowError("File exceeds maximum allowed size of 4 MB.")

    tmp_path = ""
    try:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name

        doc = pymupdf.open(tmp_path)
        pages_text: list[str] = []
        ocr_used = False
        ocr_available = True

        try:
            for page in doc:
                txt = page.get_text("text") or ""
                if len(txt.strip()) < 20:
                    ocr_txt, ok = _try_ocr_page(page)
                    if ok and ocr_txt.strip():
                        txt = ocr_txt
                        ocr_used = True
                    elif not ok:
                        ocr_available = False
                pages_text.append(txt)
        finally:
            doc.close()

        full_text = "\n".join(pages_text)
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)

    gross_salary = _extract_amount_near(
        full_text,
        [
            r"gross\s+salary[^\d\n]{0,40}([\d,]+(?:\.\d{1,2})?)",
            r"section\s*17\(1\)[^\d\n]{0,40}([\d,]+(?:\.\d{1,2})?)",
            r"total\s+salary[^\d\n]{0,40}([\d,]+(?:\.\d{1,2})?)",
        ],
    )
    tds_deducted = _extract_amount_near(
        full_text,
        [
            r"(?:total\s+tax\s+deducted|tds\s+deducted|tax\s+deducted\s+at\s+source)[^\d\n]{0,40}([\d,]+(?:\.\d{1,2})?)",
        ],
    )
    hra_received = _extract_amount_near(
        full_text,
        [r"(?:house\s+rent\s+allowance|hra\s+received|hra)[^\d\n]{0,40}([\d,]+(?:\.\d{1,2})?)"],
    )
    section_80c = _extract_amount_near(
        full_text,
        [r"(?:section\s*80c|80c\s+deduction)[^\d\n]{0,40}([\d,]+(?:\.\d{1,2})?)"],
    )
    section_80d = _extract_amount_near(
        full_text,
        [r"(?:section\s*80d|80d\s+deduction)[^\d\n]{0,40}([\d,]+(?:\.\d{1,2})?)"],
    )

    employer_match = re.search(
        r"(?:employer(?:\s+name)?|name\s+of\s+employer)\s*[:\-]\s*([^\n\r]{3,80})",
        full_text,
        flags=re.IGNORECASE,
    )
    employer_name = (
        employer_match.group(1).strip() if employer_match else "Uploaded Employer (Verify)"
    )

    pan_match = re.search(r"\b([A-Z]{5}[0-9]{4}[A-Z])\b", full_text)
    pan_masked = mask_pan(pan_match.group(1)) if pan_match else "ABCDE****F"

    warnings: list[str] = []
    if len(full_text.strip()) < 20 and not ocr_used:
        if not ocr_available:
            warnings.append(
                "Scanned PDF detected, and local OCR (pytesseract/Tesseract) is not installed. Please review and enter values manually."
            )
        else:
            warnings.append("No readable text extracted from PDF. Please enter values manually.")

    return {
        "id": f"doc-upload-{uuid.uuid4().hex[:8]}",
        "filename": filename,
        "title": f"Form 16 — {filename}",
        "category": "Income",
        "issuer": employer_name,
        "status": "Needs Review",
        "requires_confirmation": True,
        "ocr_used": ocr_used,
        "warnings": warnings,
        "extracted_fields": {
            "gross_salary_inr": gross_salary or 0.0,
            "tds_deducted_inr": tds_deducted or 0.0,
            "hra_received_inr": hra_received or 0.0,
            "section_80c_inr": section_80c or 0.0,
            "section_80d_inr": section_80d or 0.0,
            "pan_masked": pan_masked,
        },
    }
