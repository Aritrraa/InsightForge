import os
import httpx
import logging
from fastapi import HTTPException

logger = logging.getLogger(__name__)
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .base import LLMProvider

class GroqProvider(LLMProvider):
    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type(httpx.HTTPError)
    )
    async def generate(self, api_key: str, system: str, user_msg: str) -> str:
        model = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": model, 
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user_msg}], 
                    "temperature": 0.3
                }
            )
            # Raise an exception for bad status codes (429, 500, etc) so tenacity will retry
            r.raise_for_status()
            
            data = r.json()
            try:
                return data["choices"][0]["message"]["content"]
            except Exception as e:
                logger.error(f"Failed to parse Groq response: {data}", exc_info=True)
                raise HTTPException(status_code=500, detail=f"Groq parsing error: {e}")
