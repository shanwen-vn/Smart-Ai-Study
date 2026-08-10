from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ProcessTextRequest(BaseModel):
    prompt: str = Field(..., min_length=1)


class AIAnalysisResponse(BaseModel):
    filename: Optional[str] = None
    result: str


class AIAnalyzeResponse(BaseModel):
    filename: str
    result: str


class AILogResponse(BaseModel):
    id: int
    filename: Optional[str] = None
    prompt: str
    result: str
    created_at: datetime

    model_config = {"from_attributes": True}
