"""
General-purpose helper utilities.
"""

import io
import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from PIL import Image

from app.config import settings


# Formats we accept, mapped to the extension the file is saved with.
ALLOWED_IMAGE_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "GIF": ".gif", "BMP": ".bmp"}


def generate_unique_filename(extension: str) -> str:
    """
    Return a collision-free filename from a timestamp and short UUID.

    Example: ``20240615_143022_a1b2c3d4.jpg``
    """
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return f"{ts}_{uuid.uuid4().hex[:8]}{extension}"


def ensure_upload_dir() -> str:
    """Create the uploads directory if it does not exist and return its path."""
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    return settings.UPLOAD_DIR


def save_upload_file(file_bytes: bytes) -> str:
    """
    Check that the bytes are a real image within the size limit, then save them.

    The extension comes from the decoded image format, never the client's
    filename, so nothing but images is ever served back from /uploads.
    Raises ValueError with a user-facing message if the file is rejected.
    Returns the root-relative path to the saved file with forward slashes.
    """
    if len(file_bytes) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise ValueError(f"Image is larger than {settings.MAX_UPLOAD_SIZE_MB} MB.")
    try:
        with Image.open(io.BytesIO(file_bytes)) as img:
            fmt = img.format
            img.verify()
    except Exception:
        raise ValueError("Uploaded file is not a valid image.")
    if fmt not in ALLOWED_IMAGE_FORMATS:
        raise ValueError(f"Unsupported image format: {fmt}.")

    safe_name = generate_unique_filename(ALLOWED_IMAGE_FORMATS[fmt])
    with open(os.path.join(ensure_upload_dir(), safe_name), "wb") as f:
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
