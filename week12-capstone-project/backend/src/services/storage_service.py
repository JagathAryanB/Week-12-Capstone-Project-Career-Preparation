"""Safe file upload validation and local storage service."""

from pathlib import Path
import uuid

from fastapi import HTTPException, UploadFile, status

from utils.config import get_settings

ALLOWED_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".pdf",
    ".txt",
    ".md",
    ".csv",
    ".json",
    ".zip",
}


async def save_upload(file: UploadFile) -> tuple[str, str, int]:
    """Validate and persist an uploaded file, returning (stored_name, content_type, size_bytes)."""
    settings = get_settings()
    original_name = Path(file.filename or "attachment.bin").name
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'.",
        )

    content = await file.read()
    size_bytes = len(content)
    if size_bytes == 0:
        raise HTTPException(status_code=400, detail="Uploaded file cannot be empty.")
    if size_bytes > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_BYTES} bytes.",
        )

    upload_root = Path(settings.UPLOAD_DIR)
    upload_root.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    target_path = (upload_root / stored_name).resolve()
    if upload_root.resolve() not in target_path.parents:
        raise HTTPException(status_code=400, detail="Invalid file path.")

    target_path.write_bytes(content)
    return stored_name, file.content_type or "application/octet-stream", size_bytes


def resolve_upload_path(stored_filename: str) -> Path:
    """Safely resolve a stored upload file path inside UPLOAD_DIR."""
    upload_root = Path(get_settings().UPLOAD_DIR).resolve()
    candidate = (upload_root / Path(stored_filename).name).resolve()
    if upload_root not in candidate.parents or not candidate.is_file():
        raise HTTPException(status_code=404, detail="Attachment file not found.")
    return candidate

