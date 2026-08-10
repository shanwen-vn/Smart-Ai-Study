import logging

from google import genai
from google.genai import types

from app.core.config import settings

logger = logging.getLogger(__name__)


class GeminiService:
    """Business logic for Gemini text and multimodal analysis."""

    def __init__(self) -> None:
        self.client = genai.Client(api_key=settings.GEMINI_API_KEY)

    async def analyze_text(self, prompt: str) -> str:
        """Analyze a text prompt with Gemini."""
        if not prompt or not prompt.strip():
            raise ValueError("Prompt không được để trống.")

        try:
            response = await self.client.aio.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
            )
            result = response.text

            if not result:
                raise RuntimeError("Gemini không trả về nội dung.")

            return result
        except Exception:
            logger.exception("Gemini text analysis failed")
            raise

    async def process_file_content(
        self,
        file_bytes: bytes,
        mime_type: str,
        prompt: str,
    ) -> str:
        """Analyze an uploaded file plus a prompt with Gemini."""
        if not file_bytes:
            raise ValueError("File không có nội dung.")

        if not prompt or not prompt.strip():
            raise ValueError("Prompt không được để trống.")

        try:
            file_part = types.Part.from_bytes(
                data=file_bytes,
                mime_type=mime_type,
            )

            response = await self.client.aio.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=[file_part, prompt],
            )
            result = response.text

            if not result:
                raise RuntimeError("Gemini không trả về nội dung.")

            return result
        except Exception:
            logger.exception("Gemini file analysis failed")
            raise

    async def close(self) -> None:
        """Release the async HTTP client resources."""
        await self.client.aio.aclose()


gemini_service = GeminiService()
