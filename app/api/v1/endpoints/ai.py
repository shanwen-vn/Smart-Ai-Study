from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.crud import crud_ai
from app.db.session import get_db
from app.schemas.ai import (
    AIAnalysisResponse,
    AIAnalyzeResponse,
    AILogResponse,
    ProcessTextRequest,
)
from app.services.gemini_service import gemini_service

router = APIRouter()

DEFAULT_FILE_PROMPT = (
    "Hãy tóm tắt nội dung chính và trích xuất các điểm quan trọng "
    "trong tài liệu này."
)


@router.post(
    "/analyze",
    response_model=AIAnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Phân tích đoạn văn bằng AI",
)
async def analyze_content(payload: ProcessTextRequest):
    try:
        result = await gemini_service.analyze_text(payload.prompt)
        return AIAnalysisResponse(result=result)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Lỗi khi gọi Gemini: {str(exc)}",
        ) from exc


@router.post(
    "/analyze-file",
    response_model=AIAnalyzeResponse,
    summary="Phân tích file bằng Gemini",
)
async def analyze_file(
    file: UploadFile = File(...),
    prompt: str = Form(DEFAULT_FILE_PROMPT),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vui lòng tải lên một file hợp lệ.",
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    try:
        file_bytes = await file.read()

        if not file_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File tải lên không có nội dung.",
            )

        if len(file_bytes) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File vượt quá giới hạn {settings.MAX_UPLOAD_SIZE_MB} MB.",
            )

        mime_type = file.content_type or "application/octet-stream"

        ai_result = await gemini_service.process_file_content(
            file_bytes=file_bytes,
            mime_type=mime_type,
            prompt=prompt,
        )

        crud_ai.create_ai_log(
            db=db,
            filename=file.filename,
            prompt=prompt,
            result=ai_result,
        )

        return AIAnalyzeResponse(
            filename=file.filename,
            result=ai_result,
        )

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Lỗi khi gọi Gemini: {str(exc)}",
        ) from exc


@router.get(
    "/history",
    response_model=List[AILogResponse],
)
def read_ai_history(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    if skip < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="skip không được âm.",
        )

    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="limit phải nằm trong khoảng 1-100.",
        )

    return crud_ai.get_ai_logs(
        db=db,
        skip=skip,
        limit=limit,
    )
