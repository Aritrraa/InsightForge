import os
import httpx
import logging
from fastapi import HTTPException

from .base import LLMProvider
from .groq_resilience import (
    GroqAPIError,
    GroqRateLimitError,
    post_groq_chat_with_retry,
)

logger = logging.getLogger(__name__)


class GroqProvider(LLMProvider):
    async def generate(self, api_key: str, system: str, user_msg: str) -> str:
        model = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user_msg},
            ],
            "temperature": 0.3,
        }
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                data = await post_groq_chat_with_retry(client, api_key, payload)
        except GroqRateLimitError as exc:
            raise HTTPException(status_code=429, detail=exc.message) from exc
        except GroqAPIError as exc:
            status = exc.status_code if 400 <= exc.status_code < 600 else 502
            raise HTTPException(status_code=status, detail=exc.message) from exc

        try:
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error("Failed to parse Groq response choices", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Groq parsing error: {e}") from e
