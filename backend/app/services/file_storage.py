import io
import uuid
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, UploadFile, status
from PIL import Image

UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


async def save_validated_image(file: Optional[UploadFile]) -> Optional[str]:
    """Validate uploaded image (type, magic bytes, size) and save safely to uploads/."""
    if file is None or not file.filename:
        return None

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported image extension '{ext}'. Allowed: JPG, PNG, WEBP.",
        )

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image exceeds the 5 MB file size limit.",
        )

    try:
        img = Image.open(io.BytesIO(content))
        img.verify()
        img_check = Image.open(io.BytesIO(content))
        if img_check.format not in ALLOWED_FORMATS:
            raise ValueError(f"Invalid image format {img_check.format}")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted image file.",
        )

    safe_ext = ".jpg" if ext == ".jpeg" else ext
    filename = f"{uuid.uuid4().hex}{safe_ext}"
    dest = UPLOAD_DIR / filename
    dest.write_bytes(content)
    return f"/uploads/{filename}"


def resolve_upload_path(image_path: Optional[str]) -> Optional[Path]:
    """Resolve a stored /uploads/... path safely within UPLOAD_DIR."""
    if not image_path:
        return None
    name = Path(image_path).name
    candidate = (UPLOAD_DIR / name).resolve()
    if candidate.parent != UPLOAD_DIR.resolve() or not candidate.exists():
        return None
    return candidate
