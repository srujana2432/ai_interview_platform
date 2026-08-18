"""
Local filesystem storage for uploaded resumes, for local dev.
Swap this module's implementation for an S3/GCS/R2 client in production -
callers only depend on save_file() returning a URL/path string.
"""
import os
import uuid

STORAGE_DIR = os.getenv("RESUME_STORAGE_DIR", "./uploaded_resumes")
os.makedirs(STORAGE_DIR, exist_ok=True)


def save_file(user_id: str, filename: str, file_bytes: bytes) -> str:
    ext = os.path.splitext(filename)[1]
    stored_name = f"{user_id}_{uuid.uuid4().hex[:8]}{ext}"
    path = os.path.join(STORAGE_DIR, stored_name)
    with open(path, "wb") as f:
        f.write(file_bytes)
    return path
