"""
General-purpose helper utilities.
"""

import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.config import settings


def generate_unique_filename(original_filename: str) -> str:
    """
    Return a collision-free filename by prepending a timestamp and short UUID.

    Example: ``20240615_143022_a1b2c3d4_photo.jpg``
    """
    stem = Path(original_filename).stem
    suffix = Path(original_filename).suffix
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    short_id = uuid.uuid4().hex[:8]
    return f"{ts}_{short_id}_{stem}{suffix}"


def ensure_upload_dir() -> str:
    """Create the uploads directory if it does not exist and return its path."""
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    return settings.UPLOAD_DIR


def save_upload_file(file_bytes: bytes, original_filename: str) -> str:
    """
    Persist uploaded bytes to the uploads directory.

    Returns the root-relative path to the saved file with forward slashes.
    """
    upload_dir = ensure_upload_dir()
    safe_name = generate_unique_filename(original_filename)
    dest = os.path.join(upload_dir, safe_name)
    with open(dest, "wb") as f:
        f.write(file_bytes)
    # Return formatted URL path with leading slash and forward slashes
    return f"/uploads/{safe_name}"


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    """Clamp a numeric value between ``low`` and ``high``."""
    return max(low, min(high, value))


def get_session_id(header_value: Optional[str] = None) -> str:
    """Return a session identifier – either from the caller or a new UUID."""
    if header_value:
        return header_value
    return uuid.uuid4().hex
