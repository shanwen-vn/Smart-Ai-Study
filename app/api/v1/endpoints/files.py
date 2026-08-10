import os
import tempfile
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.google_drive import download_file_from_drive, upload_file_to_drive
from app.core.config import settings
from app.crud import crud_ai
from app.crud.crud_file import create_file_record, get_all_files, get_file_by_id
from app.db.session import get_db
from app.schemas.ai import AIAnalyzeResponse
from app.schemas.file import FileCreate, FileResponse
from app.services.gemini_service import gemini_service

router = APIRouter()

DEFAULT_DRIVE_PROMPT = "Tóm tắt tài liệu này."


@router.post("/upload/", response_model=FileResponse)
async def upload_and_save_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload file to Google Drive and save its metadata."""
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vui lòng tải lên một file hợp lệ.",
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    temp_file_path = None

    try:
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_file_path = temp_file.name

            total_size = 0
            while chunk := await file.read(1024 * 1024):
                total_size += len(chunk)
                if total_size > max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=(
                            f"File vượt quá giới hạn "
                            f"{settings.MAX_UPLOAD_SIZE_MB} MB."
                        ),
                    )
                temp_file.write(chunk)

        drive_result = upload_file_to_drive(
            file_path=temp_file_path,
            mime_type=file.content_type,
            custom_filename=file.filename,
        )

        file_in = FileCreate(
            filename=file.filename,
            mime_type=file.content_type,
            file_size=total_size,
            drive_file_id=drive_result["file_id"],
            drive_view_link=drive_result["view_link"],
            drive_download_link=drive_result["download_link"],
        )

        return create_file_record(db=db, file_in=file_in)

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lỗi hệ thống khi upload file: {str(exc)}",
        ) from exc
    finally:
        await file.close()
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)


@router.get("/", response_model=List[FileResponse])
def list_files(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    if skip < 0 or limit < 1 or limit > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="skip/limit không hợp lệ.",
        )

    return get_all_files(db=db, skip=skip, limit=limit)


@router.get("/{file_id}", response_model=FileResponse)
def read_file(
    file_id: str,
    db: Session = Depends(get_db),
):
    db_file = get_file_by_id(db=db, file_id=file_id)

    if not db_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy file.",
        )

    return db_file


@router.post("/analyze-drive-file", response_model=AIAnalyzeResponse)
async def analyze_drive_file(
    file_id: str,
    prompt: str = DEFAULT_DRIVE_PROMPT,
    db: Session = Depends(get_db),
):
    """Download a Google Drive file, analyze it with Gemini, and log the result."""
    try:
        file_bytes, mime_type = download_file_from_drive(file_id)

        if not file_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File trên Google Drive không có nội dung.",
            )

        ai_result = await gemini_service.process_file_content(
            file_bytes=file_bytes,
            mime_type=mime_type,
            prompt=prompt,
        )

        filename = f"drive_{file_id}"

        crud_ai.create_ai_log(
            db=db,
            filename=filename,
            prompt=prompt,
            result=ai_result,
        )

        return AIAnalyzeResponse(
            filename=filename,
            result=ai_result,
        )

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Lỗi khi xử lý file từ Google Drive: {str(exc)}",
        ) from exc
