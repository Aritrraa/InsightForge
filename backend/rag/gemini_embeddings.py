from langchain_core.embeddings import Embeddings
import httpx
import logging
from typing import List

logger = logging.getLogger(__name__)


class GeminiEmbeddingError(RuntimeError):
    """Raised when Gemini embedding generation fails."""
    pass


class GeminiEmbeddings(Embeddings):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        import concurrent.futures

        def _embed_single(text: str) -> List[float]:
            url = f"{self.base_url}/gemini-embedding-2:embedContent?key={self.api_key}"
            payload = {
                "model": "models/gemini-embedding-2",
                "content": {"parts": [{"text": text}]}
            }
            try:
                with httpx.Client(timeout=30.0) as client:
                    resp = client.post(url, json=payload)
                    if resp.status_code == 200:
                        values = resp.json().get("embedding", {}).get("values")
                        if not values:
                            raise GeminiEmbeddingError("Gemini embedding response missing 'embedding.values'")
                        return values
                    logger.error(f"Gemini Embed error: {resp.status_code} - {resp.text}")
                    raise GeminiEmbeddingError(f"Gemini embedding API returned HTTP {resp.status_code}")
            except GeminiEmbeddingError:
                raise
            except Exception as e:
                logger.error(f"Gemini Embed exception: {e}", exc_info=True)
                raise GeminiEmbeddingError(f"Gemini embedding request failed: {e}") from e

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            embeddings_list = list(executor.map(_embed_single, texts))

        return embeddings_list

    def embed_query(self, text: str) -> List[float]:
        url = f"{self.base_url}/gemini-embedding-2:embedContent?key={self.api_key}"
        payload = {
            "model": "models/gemini-embedding-2",
            "content": {
                "parts": [{"text": text}]
            }
        }
        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(url, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    values = data.get("embedding", {}).get("values")
                    if not values:
                        raise GeminiEmbeddingError("Gemini query embedding response missing 'embedding.values'")
                    return values
                logger.error(f"Gemini Embeddings query error: {resp.status_code} - {resp.text}")
                raise GeminiEmbeddingError(f"Gemini query embedding API returned HTTP {resp.status_code}")
        except GeminiEmbeddingError:
            raise
        except Exception as e:
            logger.error(f"Gemini Embeddings query exception: {e}", exc_info=True)
            raise GeminiEmbeddingError(f"Gemini query embedding request failed: {e}") from e
