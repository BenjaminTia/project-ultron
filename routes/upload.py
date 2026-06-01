from fastapi import APIRouter, UploadFile, File
import os
import uuid
from pathlib import Path

router = APIRouter(prefix="/api")

UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_IMAGE = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}
ALLOWED_DOCS = {".txt", ".pdf", ".csv", ".md", ".json", ".py", ".js", ".html", ".css"}


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_IMAGE and ext not in ALLOWED_DOCS:
        return {"error": f"File type {ext} not supported. Allowed: images + docs"}

    file_id = str(uuid.uuid4())
    safe_name = f"{file_id}{ext}"
    path = UPLOAD_DIR / safe_name

    content = await file.read()
    path.write_bytes(content)

    is_image = ext in ALLOWED_IMAGE
    url = f"/api/files/{safe_name}"

    return {
        "id": file_id,
        "filename": file.filename,
        "url": url,
        "path": str(path),
        "is_image": is_image,
        "size": len(content),
    }
