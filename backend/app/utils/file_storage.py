import os
import uuid
import asyncio
from pathlib import Path
from fastapi import UploadFile, HTTPException, status
from app.config import settings

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".zip", ".tar.gz", ".pptx", ".txt", ".py", ".ipynb"}
MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024 # 25 MB

class FileStorageService:
    def __init__(self, upload_dir: str = settings.UPLOAD_DIR):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    async def save_file(self, upload_file: UploadFile) -> dict:
        filename = upload_file.filename or "deliverable"
        ext = Path(filename).suffix.lower()
        
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File extension '{ext}' not allowed. Allowed types: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
            )
            
        unique_name = f"{uuid.uuid4().hex}_{filename}"
        target_path = self.upload_dir / unique_name
        
        size = 0
        def write_sync():
            nonlocal size
            with open(target_path, "wb") as out_file:
                while True:
                    chunk = upload_file.file.read(1024 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > MAX_FILE_SIZE_BYTES:
                        raise ValueError("File size limit exceeded")
                    out_file.write(chunk)

        try:
            await asyncio.to_thread(write_sync)
        except ValueError:
            if target_path.exists():
                target_path.unlink()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File exceeds maximum allowed size of {MAX_FILE_SIZE_BYTES // (1024 * 1024)}MB"
            )
        except Exception as e:
            if target_path.exists():
                target_path.unlink()
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to save file: {e}")
                
        return {
            "original_name": filename,
            "stored_name": unique_name,
            "file_path": str(target_path),
            "file_size": size,
            "file_type": ext,
            "relative_url": f"/api/v1/submissions/files/{unique_name}"
        }

    def get_file_path(self, stored_name: str) -> Path:
        safe_name = Path(stored_name).name
        target = self.upload_dir / safe_name
        if not target.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        return target

file_storage_service = FileStorageService()

