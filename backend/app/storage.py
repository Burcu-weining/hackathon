import io
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

from .config import Settings
from .errors import AppError

ALLOWED_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


class ImageStorage:
    """Local private storage used until Supabase credentials are configured."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.root = Path(settings.local_storage_dir)

    async def save(self, owner_id: UUID, upload: UploadFile) -> str:
        if upload.content_type not in ALLOWED_TYPES:
            raise AppError(415, "Only JPEG, PNG, and WEBP images are supported.", "unsupported_image_type")
        raw = await upload.read(self.settings.max_upload_bytes + 1)
        if len(raw) > self.settings.max_upload_bytes:
            raise AppError(413, "Image is larger than the 10 MB limit.", "image_too_large")
        try:
            image = Image.open(io.BytesIO(raw))
            image.verify()
            image = Image.open(io.BytesIO(raw))
        except (UnidentifiedImageError, OSError) as exc:
            raise AppError(422, "The uploaded file is not a valid image.", "invalid_image") from exc
        suffix = ALLOWED_TYPES[upload.content_type]
        relative = f"{owner_id}/{uuid4().hex}.{suffix}"
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        image.save(target, format={"jpg": "JPEG", "png": "PNG", "webp": "WEBP"}[suffix], exif=b"")
        return relative

    def delete(self, relative_path: str) -> None:
        path = self.root / relative_path
        if path.exists():
            path.unlink()

    def read(self, relative_path: str) -> bytes:
        path = self.root / relative_path
        if not path.is_file():
            raise AppError(404, "Stored image not found.", "image_not_found")
        return path.read_bytes()
