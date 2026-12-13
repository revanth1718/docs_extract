import base64
import io
import threading
from pathlib import Path

from PIL import Image

from . import config

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}
DOCLING_EXT = {".pdf", ".docx", ".pptx", ".xlsx", ".html", ".htm"}
TEXT_EXT = {".txt", ".md", ".csv", ".json", ".xml"}
SUPPORTED = IMAGE_EXT | DOCLING_EXT | TEXT_EXT

_converter = None
_lock = threading.Lock()


def _docling(path):
    global _converter
    with _lock:
        if _converter is None:
            from docling.document_converter import DocumentConverter

            _converter = DocumentConverter()
        return _converter.convert(path).document.export_to_markdown()


def _image_b64(path):
    image = Image.open(path).convert("RGB")
    image.thumbnail((1600, 1600))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=90)
    return base64.b64encode(buffer.getvalue()).decode()


def load(path, filename):
    ext = Path(filename).suffix.lower()
    if ext in IMAGE_EXT:
        text = ""
        if config.VERIFY_IMAGES_WITH_OCR:
            try:
                text = _docling(path)
            except Exception:
                text = ""
        return {"route": "vision", "text": text, "image": _image_b64(path)}
    if ext in DOCLING_EXT:
        return {"route": "text", "text": _docling(path), "image": None}
    return {"route": "text", "text": Path(path).read_text(errors="ignore"), "image": None}
