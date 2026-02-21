"""
Validation utilities
"""
import re
from typing import Optional
from urllib.parse import urlparse


def validate_url(url: str) -> bool:
    """Validate URL format"""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False


def validate_file_extension(filename: str, allowed_extensions: list) -> bool:
    """Validate file extension"""
    if not filename:
        return False

    ext = filename.rsplit('.', 1)[-1].lower()
    return ext in allowed_extensions


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal"""
    # Remove path separators
    filename = filename.replace('/', '_').replace('\\', '_')

    # Remove special characters
    filename = re.sub(r'[^\w\-_\.]', '_', filename)

    # Limit length
    if len(filename) > 255:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        filename = name[:250] + ('.' + ext if ext else '')

    return filename


def validate_chunk_params(chunk_size: int, chunk_overlap: int) -> tuple:
    """Validate and adjust chunking parameters"""
    # Enforce limits
    chunk_size = max(100, min(chunk_size, 2048))
    chunk_overlap = max(0, min(chunk_overlap, chunk_size // 2))

    return chunk_size, chunk_overlap