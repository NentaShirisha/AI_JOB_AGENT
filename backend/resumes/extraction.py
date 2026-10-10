import re
from io import BytesIO
from pathlib import Path

import fitz
from docx import Document

from .exceptions import (
    CorruptedDocumentError,
    EmptyDocumentError,
    ScannedPDFError,
    UnsupportedFileTypeError,
)

MIN_TEXT_LENGTH = 30


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_from_pdf(file_bytes: bytes) -> tuple[str, str | None]:
    try:
        document = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise CorruptedDocumentError("The PDF file appears to be corrupted.") from exc

    try:
        parts: list[str] = []
        for page in document:
            parts.append(page.get_text("text"))
        text = clean_text("\n".join(parts))
    finally:
        document.close()

    if len(text) < MIN_TEXT_LENGTH:
        raise ScannedPDFError(
            "This PDF appears to be scanned/image-based. OCR support will be added in a later phase."
        )
    return text, None


def extract_from_docx(file_bytes: bytes) -> tuple[str, str | None]:
    try:
        document = Document(BytesIO(file_bytes))
    except Exception as exc:
        raise CorruptedDocumentError("The DOCX file appears to be corrupted.") from exc

    blocks: list[str] = []
    for paragraph in document.paragraphs:
        line = paragraph.text.strip()
        if not line:
            continue
        style = (paragraph.style.name or "").lower()
        if "heading" in style:
            blocks.append(f"## {line}")
        else:
            blocks.append(line)

    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                blocks.append(" | ".join(cells))

    text = clean_text("\n".join(blocks))
    if len(text) < MIN_TEXT_LENGTH:
        raise EmptyDocumentError("The document does not contain enough readable text.")
    return text, None


def extract_resume_text(filename: str, file_bytes: bytes) -> tuple[str, str | None]:
    extension = Path(filename).suffix.lower()
    if extension == ".pdf":
        return extract_from_pdf(file_bytes)
    if extension == ".docx":
        return extract_from_docx(file_bytes)
    raise UnsupportedFileTypeError(f"Unsupported file type: {extension}")
