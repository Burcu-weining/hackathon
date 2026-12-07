from uuid import UUID

from fastapi import UploadFile

from .config import Settings
from .storage import ImageStorage


class SupabaseImageStorage(ImageStorage):
    def __init__(self, settings: Settings):
        super().__init__(settings)
        from .supabase_adapter import make_client
        self.client = make_client(settings)

    async def save(self, owner_id: UUID, upload: UploadFile) -> str:
        path = await super().save(owner_id, upload)
        try:
            data = (self.root / path).read_bytes()
            self.client.storage.from_(self.settings.supabase_storage_bucket).upload(path, data, {"content-type": upload.content_type or "application/octet-stream", "upsert": "false"})
            return path
        finally:
            ImageStorage.delete(self, path)

    def delete(self, relative_path: str) -> None:
        self.client.storage.from_(self.settings.supabase_storage_bucket).remove([relative_path])
        super().delete(relative_path)

    def read(self, relative_path: str) -> bytes:
        return self.client.storage.from_(self.settings.supabase_storage_bucket).download(relative_path)
