import os
from pathlib import Path
from uuid import uuid4
from fastapi import UploadFile

from app.core.config import settings


def ensure_upload_dir() -> None:
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)


def save_upload(file: UploadFile, folder: str) -> str:
    ensure_upload_dir()
    target_dir = Path(settings.UPLOAD_DIR) / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    ext = os.path.splitext(file.filename or '')[1]
    file_name = f'{uuid4().hex}{ext}'
    file_path = target_dir / file_name
    with open(file_path, 'wb') as buffer:
        buffer.write(file.file.read())
    return str(file_path)
