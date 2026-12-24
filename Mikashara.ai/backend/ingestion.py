# backend/ingestion.py
import logging
from pathlib import Path
from typing import List, Dict, Any, Tuple
import fitz  # PyMuPDF
from backend.config import ENABLE_OCR

logger = logging.getLogger(__name__)

def extract_pages_from_pdf(pdf_path: str) -> Tuple[List[Dict[str, Any]], int]:
    """
    Extracts text page-by-page from a PDF file.
    If a page has minimal or no text and ENABLE_OCR is True, attempts OCR fallback.
    Returns (list of {'page_number': int, 'text': str, 'ocr_used': bool}, total_pages).
    """
    pages_data = []
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    doc = fitz.open(str(path))
    total_pages = len(doc)

    for page_idx in range(total_pages):
        page = doc[page_idx]
        page_num = page_idx + 1
        page_text = page.get_text("text").strip()
        ocr_used = False

        # If page text is very sparse (e.g. scanned image), try OCR
        if len(page_text) < 30 and ENABLE_OCR:
            try:
                import pytesseract
                from PIL import Image
                import io

                pix = page.get_pixmap(dpi=150)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_text = pytesseract.image_to_string(img).strip()
                if len(ocr_text) > len(page_text):
                    page_text = ocr_text
                    ocr_used = True
            except Exception as e:
                logger.warning(f"OCR failed for page {page_num} in {pdf_path}: {e}")

        pages_data.append({
            "page_number": page_num,
            "text": page_text,
            "ocr_used": ocr_used
        })

    doc.close()
    return pages_data, total_pages
