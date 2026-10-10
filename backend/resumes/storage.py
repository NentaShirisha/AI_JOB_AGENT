import uuid
from pathlib import Path

from django.utils.text import get_valid_filename

from .validators import sanitize_filename


def resume_upload_path(instance, filename: str) -> str:
    safe_name = get_valid_filename(sanitize_filename(filename))
    stem = Path(safe_name).stem[:80] or "resume"
    ext = Path(safe_name).suffix.lower()
    unique = uuid.uuid4().hex[:12]
    user_id = instance.candidate.user_id
    return f"resumes/{user_id}/{unique}_{stem}{ext}"
