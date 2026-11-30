
import os
import re
import shutil
import math

from pathlib import Path

import pymupdf
import pytesseract

from PIL import Image, ImageOps


# TESSERACT CONFIGURATION
DEFAULT_TESSERACT_PATH = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

TESSERACT_PATH = (
    os.getenv("TESSERACT_CMD")
    or shutil.which("tesseract")
    or DEFAULT_TESSERACT_PATH
)

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


# SUPPORTED FILE TYPES
ALLOWED_EXTENSIONS = {
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png"
}

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PDF_PAGES = 10
MAX_IMAGE_PIXELS = 20_000_000
MAX_TEXT_LENGTH = 100_000


# CHECK OCR AVAILABILITY
def check_ocr_available():

    try:

        version = pytesseract.get_tesseract_version()
        languages = pytesseract.get_languages(config="")

        return {
            "available": "eng" in languages,
            "version": str(version),
            "languages": languages
        }

    except Exception:

        return {
            "available": False,
            "message": "Tesseract OCR is unavailable"
        }


# PREPROCESS IMAGE
def preprocess_image(image):

    width, height = image.size

    if width * height > MAX_IMAGE_PIXELS:
        raise ValueError("Image resolution is too large")

    image = ImageOps.exif_transpose(image)

    image = ImageOps.grayscale(image)

    image = ImageOps.autocontrast(image)

    return image


# EXTRACT TEXT FROM IMAGE
def extract_image_text(file_path):

    with Image.open(file_path) as image:

        if image.format not in {"JPEG", "PNG"}:
            raise ValueError("Unsupported image format")

        processed_image = preprocess_image(image)

        text = pytesseract.image_to_string(
            processed_image,
            lang="eng",
            config="--psm 6",
            timeout=30
        )

    return text.strip()


# EXTRACT TEXT FROM PDF
def extract_pdf_text(file_path):

    extracted_pages = []

    with pymupdf.open(file_path) as document:

        if not document.is_pdf:
            raise ValueError("Invalid PDF document")

        if document.needs_pass:
            raise ValueError(
                "Password-protected PDFs are not supported"
            )

        if len(document) > MAX_PDF_PAGES:
            raise ValueError(
                "PDF must contain at most 10 pages"
            )

        for page in document:

            # Extract existing digital text
            text = page.get_text().strip()

            # Use OCR if the page contains little text
            if len(text) < 50:

                scale = min(
                    2.0,
                    math.sqrt(
                        MAX_IMAGE_PIXELS /
                        max(page.rect.width * page.rect.height, 1)
                    )
                )

                pixmap = page.get_pixmap(
                    matrix=pymupdf.Matrix(scale, scale),
                    colorspace=pymupdf.csRGB,
                    alpha=False
                )

                image = Image.frombytes(
                    "RGB",
                    [pixmap.width, pixmap.height],
                    pixmap.samples
                )

                processed_image = preprocess_image(image)

                text = pytesseract.image_to_string(
                    processed_image,
                    lang="eng",
                    config="--psm 6",
                    timeout=30
                )

            extracted_pages.append(text.strip())

    return "\n\n".join(extracted_pages)


# EXTRACT TEXT FROM LAB REPORT
def extract_report_text(file_path):

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError("Lab report not found")

    extension = path.suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type")

    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("File exceeds the 10 MB limit")

    if extension == ".pdf":

        text = extract_pdf_text(path)

    else:

        text = extract_image_text(path)

    if len(text) > MAX_TEXT_LENGTH:
        raise ValueError("Extracted text is too large")

    return text


# LABORATORY TEST PATTERNS
LAB_PATTERNS = {

    "tsh": r"\b(?:TSH|Thyroid Stimulating Hormone)\b",

    "t3": r"\b(?:Total T3|T3|Triiodothyronine)\b",

    "t4": r"\b(?:Total T4|T4|Thyroxine)\b",

    "free_t3": r"\b(?:Free T3|FT3)\b",

    "free_t4": r"\b(?:Free T4|FT4)\b",

    "hba1c": r"\b(?:HbA1c|HBA1C|Glycated Hemoglobin)\b",

    "fasting_glucose": (
        r"\b(?:Fasting Blood Sugar|Fasting Glucose|FBS)\b"
    ),

    "random_glucose": (
        r"\b(?:Random Blood Sugar|Random Glucose|RBS)\b"
    ),

    "fasting_insulin": r"\bFasting Insulin\b",

    "total_cholesterol": r"\bTotal Cholesterol\b",

    "hdl": r"\b(?:HDL Cholesterol|HDL)\b",

    "ldl": r"\b(?:LDL Cholesterol|LDL)\b",

    "triglycerides": r"\bTriglycerides\b",

    "lh": r"\b(?:LH|Luteinizing Hormone)\b",

    "fsh": r"\b(?:FSH|Follicle Stimulating Hormone)\b",

    "testosterone": r"\b(?:Total Testosterone|Testosterone)\b",

    "prolactin": r"\bProlactin\b",

    "vitamin_d": r"\b(?:Vitamin D|25-OH Vitamin D)\b",

    "vitamin_b12": r"\b(?:Vitamin B12|B12)\b"
}


# EXTRACT POSSIBLE LABORATORY VALUES
def extract_lab_values(text):

    extracted_values = {}

    for line in text.splitlines():

        line = line.strip()

        for test_name, pattern in LAB_PATTERNS.items():

            # Avoid confusing free and total thyroid tests
            if test_name in {"t3", "t4"}:

                if re.search(
                    r"\bFree\s*T[34]\b",
                    line,
                    re.IGNORECASE
                ):
                    continue

            match = re.search(
                pattern + r"\s*[:=]?\s*(\d+(?:\.\d+)?)"
                r"\s*([A-Za-zµμ%/]+)?",
                line,
                re.IGNORECASE
            )

            if match:

                value = float(match.group(1))

                if not math.isfinite(value):
                    continue

                unit = match.group(2)

                candidate = {
                    "value": value,
                    "unit": unit,
                    "source_text": line,
                    "verified": False
                }

                extracted_values.setdefault(
                    test_name, []
                ).append(candidate)

    return extracted_values


# COMPLETE LAB REPORT PROCESSING
def process_lab_report(file_path):

    try:

        extracted_text = extract_report_text(file_path)

        if not extracted_text.strip():

            return {
                "success": False,
                "processing_status": "failed",
                "message": "No readable text found"
            }

        extracted_values = extract_lab_values(
            extracted_text
        )

        return {
            "success": True,
            "processing_status": "review_required",
            "extracted_text": extracted_text,
            "extracted_values": extracted_values,
            "total_values_detected": sum(
                len(values)
                for values in extracted_values.values()
            ),
            "message": (
                "Report processed. Please verify all "
                "extracted values before screening."
            )
        }

    except Exception:

        return {
            "success": False,
            "processing_status": "failed",
            "message": (
                "Unable to process the lab report. "
                "Check the file format, quality and size."
            )
        }
