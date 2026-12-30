"""Upload handling: validate and store per-class urls.txt exports."""

from pathlib import Path

ALLOWED_SUFFIXES = {".txt"}
URL_PREFIXES = ("http://", "https://")


def looks_like_url_file(sample_text: str) -> bool:
    for line in sample_text.splitlines():
        line = line.strip()
        if not line:
            continue
        return line.lower().startswith(URL_PREFIXES)
    return False


def save_upload(file_bytes: bytes, filename: str, url_class: str,
                settings) -> Path:
    """Validate and persist an uploaded urls.txt for the given class."""
    if Path(filename).suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError("Only .txt URL list files are accepted")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise ValueError(f"File exceeds {settings.max_upload_mb} MB limit")

    sample = file_bytes[:8192].decode("utf-8", errors="replace")
    if not looks_like_url_file(sample):
        raise ValueError("File does not appear to contain URLs (one per line)")

    dest = settings.class_dir(url_class, "uploads") / "urls.txt"
    dest.write_bytes(file_bytes)
    return dest
