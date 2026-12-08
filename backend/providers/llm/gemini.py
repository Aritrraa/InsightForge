import httpx
import logging
from fastapi import HTTPException

logger = logging.getLogger(__name__)
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .base import LLMProvider

class GeminiProvider(LLMProvider):
    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type(httpx.HTTPError)
    )
    async def generate(self, api_key: str, system: str, user_msg: str) -> str:
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}",
                json={
                    "system_instruction": {"parts": [{"text": system}]},
                    "contents": [{"parts": [{"text": user_msg}]}]
                }
            )
            # Raise an exception for bad status codes (429, 500, etc) so tenacity will retry
            r.raise_for_status()
            
            data = r.json()
            try:
                return data["candidates"][0]["content"]["parts"][0]["text"]
            except Exception as e:
                logger.error(f"Failed to parse Gemini response: {data}", exc_info=True)
                raise HTTPException(status_code=500, detail=f"Gemini parsing error: {e}")
