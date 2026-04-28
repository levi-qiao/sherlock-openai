"""File upload and download API routes."""
from __future__ import annotations

from pathlib import Path
from typing import Annotated
import uuid

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from api.dependencies import SessionManagerDep, SettingsDep
from api.schemas.api_models import FileUploadResponse

router = APIRouter(prefix="/files", tags=["files"])
CHUNK_SIZE = 1024 * 1024


@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    agent_id: str,
    session_manager: SessionManagerDep,
    settings: SettingsDep,
    file: Annotated[UploadFile, File()],
    session_id: str | None = None,
) -> FileUploadResponse:
    """上传文件到会话"""
    try:
        # 如果有 session_id，获取会话
        if session_id:
            session = session_manager.get_session(session_id)
            if not session:
                raise HTTPException(status_code=404, detail="Session not found")

        if not file.filename:
            raise HTTPException(status_code=400, detail="File name is required")

        file_ext = Path(file.filename).suffix.lower()
        allowed_extensions = set(settings.upload_allowed_extensions)
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"File type not allowed. Allowed: {', '.join(sorted(allowed_extensions))}"
            )

        unique_filename = f"{uuid.uuid4()}{file_ext}"
        upload_dir = Path(__file__).parent.parent.parent / 'uploads'
        upload_dir.mkdir(parents=True, exist_ok=True)

        file_path = upload_dir / unique_filename

        bytes_written = 0
        with open(file_path, "wb") as buffer:
            while chunk := await file.read(CHUNK_SIZE):
                bytes_written += len(chunk)
                if bytes_written > settings.upload_max_size:
                    buffer.close()
                    file_path.unlink(missing_ok=True)
                    raise HTTPException(status_code=413, detail="File is too large")
                buffer.write(chunk)

        # 如果有会话，添加到会话
        if session_id:
            session = session_manager.get_session(session_id)
            if session:
                session.add_file(str(file_path))

        return FileUploadResponse(
            file_path=str(file_path),
            file_name=file.filename,
            file_size=bytes_written
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")


@router.get("/download/{file_name}")
def download_file(file_name: str) -> FileResponse:
    """下载生成的文件"""
    safe_name = Path(file_name).name
    if safe_name != file_name or not safe_name:
        raise HTTPException(status_code=400, detail="Invalid file name")

    output_dir = Path(__file__).parent.parent.parent / 'outputs'
    file_path = output_dir / safe_name

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        path=file_path,
        filename=safe_name,
        media_type='application/octet-stream'
    )
