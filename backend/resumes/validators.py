import re
from pathlib import Path

from django.conf import settings

from .exceptions import FileTooLargeError, UnsupportedFileTypeError

MAGIC_SIGNATURES = {
    b"%PDF": {".pdf"},
    b"PK\x03\x04": {".docx"},
}


def sanitize_filename(name: str) -> str:
    base = Path(name).name
    base = re.sub(r"[^\w.\- ]", "_", base)
    base = base.strip(" .")
    if not base:
        base = "resume"
    return base[:180]


def validate_upload(filename: str, content: bytes) -> str:
    if len(content) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise FileTooLargeError(
            f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB."
        )

    extension = Path(filename).suffix.lower()
    if extension not in settings.ALLOWED_RESUME_EXTENSIONS:
        raise UnsupportedFileTypeError(
            "Only PDF and DOCX resume files are allowed."
        )

    matched = False
    for signature, extensions in MAGIC_SIGNATURES.items():
        if content.startswith(signature) and extension in extensions:
            matched = True
            break
    if not matched:
        raise UnsupportedFileTypeError(
            "File content does not match a valid PDF or DOCX document."
        )

    return extension
