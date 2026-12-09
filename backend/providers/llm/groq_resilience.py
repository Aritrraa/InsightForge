"""Resilient Groq HTTP client and batched sentiment helpers."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import asyncio
import json
import logging
import os

import httpx

logger = logging.getLogger(__name__)

RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"


class GroqAPIError(RuntimeError):
    """Structured error raised when a Groq request fails."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 502,
        retryable: bool = False,
        retry_after: Optional[float] = None,
    ):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.retryable = retryable
        self.retry_after = retry_after


class GroqRateLimitError(GroqAPIError):
    """Raised when Groq HTTP 429 rate-limit retries are exhausted."""


@dataclass
class BatchSentimentOutcome:
    """Result of batched sentiment classification distinguishing partial failures."""

    predictions: List[Dict[str, Any]] = field(default_factory=list)
    failed_batches: List[Dict[str, Any]] = field(default_factory=list)
    total_requested: int = 0

    @property
    def partial(self) -> bool:
        return bool(self.predictions and self.failed_batches)

    @property
    def failed_count(self) -> int:
        return sum(int(b.get("count", 0)) for b in self.failed_batches)

    @property
    def warnings(self) -> List[str]:
        if not self.failed_batches:
            return []
        return [
            f"{self.failed_count} of {self.total_requested} sentiment items failed after retries "
            f"(first error: {self.failed_batches[0].get('error', 'rate limited')})."
        ]


def _env_int(name: str, default: int, *, min_val: int = 1, max_val: int = 100) -> int:
    try:
        val = int(os.getenv(name, str(default)))
    except ValueError:
        val = default
    return max(min_val, min(val, max_val))


def _env_float(name: str, default: float, *, min_val: float = 0.0, max_val: float = 120.0) -> float:
    try:
        val = float(os.getenv(name, str(default)))
    except ValueError:
        val = default
    return max(min_val, min(val, max_val))


def parse_retry_after(headers: Any, *, max_backoff: float = 20.0) -> Optional[float]:
    """Parse numeric Retry-After header seconds bounded cleanly to max_backoff."""
    if not headers:
        return None
    raw = headers.get("retry-after") or headers.get("Retry-After")
    if raw is None:
        return None
    try:
        seconds = float(str(raw).strip())
        if seconds < 0:
            return None
        return min(seconds, max_backoff)
    except ValueError:
        return None


async def post_groq_chat_with_retry(
    client: httpx.AsyncClient,
    api_key: str,
    payload: Dict[str, Any],
    *,
    max_retries: Optional[int] = None,
    base_backoff: Optional[float] = None,
    max_backoff: Optional[float] = None,
) -> Dict[str, Any]:
    """Execute a Groq chat-completion call with bounded exponential backoff & Retry-After."""
    attempts = max_retries if max_retries is not None else _env_int("GROQ_MAX_RETRIES", 3, min_val=1, max_val=10)
    base = base_backoff if base_backoff is not None else _env_float("GROQ_BASE_BACKOFF_SECONDS", 1.5, min_val=0.0)
    cap = max_backoff if max_backoff is not None else _env_float("GROQ_MAX_BACKOFF_SECONDS", 20.0, min_val=0.1)

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    last_err: Optional[GroqAPIError] = None
    for attempt in range(attempts):
        try:
            resp = await client.post(GROQ_CHAT_URL, headers=headers, json=payload)
        except httpx.RequestError as exc:
            last_err = GroqAPIError(
                f"Groq network error: {type(exc).__name__}",
                status_code=503,
                retryable=True,
            )
            if attempt + 1 < attempts:
                delay = min(cap, base * (2 ** attempt))
                logger.warning("Groq transport error (%s), retrying in %.2fs (attempt %d/%d)", type(exc).__name__, delay, attempt + 1, attempts)
                await asyncio.sleep(delay)
                continue
            raise last_err from exc

        if resp.status_code == 200:
            try:
                return resp.json()
            except Exception as exc:
                raise GroqAPIError(f"Invalid JSON from Groq: {exc}", status_code=502, retryable=False) from exc

        safe_msg = ""
        try:
            err_json = resp.json()
            if isinstance(err_json, dict):
                safe_msg = str(err_json.get("error", {}).get("message") or "")[:240]
        except Exception:
            safe_msg = (getattr(resp, "text", "") or "")[:240]

        is_retryable = resp.status_code in RETRYABLE_STATUS_CODES
        retry_after = parse_retry_after(getattr(resp, "headers", None), max_backoff=cap)
        err_cls = GroqRateLimitError if resp.status_code == 429 else GroqAPIError
        last_err = err_cls(
            f"Groq API returned HTTP {resp.status_code}" + (f": {safe_msg}" if safe_msg else ""),
            status_code=resp.status_code,
            retryable=is_retryable,
            retry_after=retry_after,
        )

        if not is_retryable:
            logger.error("Non-retryable Groq error HTTP %s", resp.status_code)
            raise last_err

        if attempt + 1 < attempts:
            delay = retry_after if retry_after is not None else min(cap, base * (2 ** attempt))
            logger.warning(
                "Groq transient HTTP %s, retrying in %.2fs (attempt %d/%d)",
                resp.status_code,
                delay,
                attempt + 1,
                attempts,
            )
            await asyncio.sleep(delay)
            continue

        logger.error("Groq HTTP %s persisted after %d attempt(s)", resp.status_code, attempts)
        raise last_err

    assert last_err is not None
    raise last_err


async def process_sentiment_batch(
    client: httpx.AsyncClient,
    batch: List[str],
    api_key: str,
) -> List[Dict[str, Any]]:
    """Classify a single batch of texts with retry resilience; raises GroqAPIError on failure."""
    prompt = (
        "Analyze sentiment (POSITIVE, NEGATIVE, or NEUTRAL) for the following texts. "
        "Return ONLY a JSON object with a key 'results' mapping to an array of objects: "
        "{'label': string, 'score': float}. Maintain the exact order.\n\nTexts:\n"
    )
    for t in batch:
        prompt += f"- {t[:200]}\n"

    payload = {
        "model": os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
    }

    data = await post_groq_chat_with_retry(client, api_key, payload)
    try:
        raw_content = data["choices"][0]["message"]["content"]
        parsed = json.loads(raw_content)
        batch_results = parsed.get("results")
        if not isinstance(batch_results, list):
            raise ValueError("Missing 'results' list in Groq sentiment JSON")
    except Exception as exc:
        raise GroqAPIError(f"Malformed Groq sentiment response: {exc}", status_code=502, retryable=False) from exc

    normalized: List[Dict[str, Any]] = []
    for idx in range(len(batch)):
        if idx < len(batch_results) and isinstance(batch_results[idx], dict):
            item = batch_results[idx]
            label = str(item.get("label", "NEUTRAL")).upper()
            if label not in ("POSITIVE", "NEGATIVE", "NEUTRAL"):
                label = "NEUTRAL"
            try:
                score = float(item.get("score", 0.5))
            except (TypeError, ValueError):
                score = 0.5
            normalized.append({"label": label, "score": score})
        else:
            normalized.append({"label": "NEUTRAL", "score": 0.5})
    return normalized


async def run_groq_sentiment_batches(
    texts: List[str],
    api_key: str,
    *,
    batch_size: Optional[int] = None,
    max_concurrency: Optional[int] = None,
    batch_delay: Optional[float] = None,
) -> BatchSentimentOutcome:
    """Run batched sentiment analysis with configurable throttling and explicit failure tracking."""
    if not texts:
        return BatchSentimentOutcome(total_requested=0)

    bsize = batch_size if batch_size is not None else _env_int("GROQ_SENTIMENT_BATCH_SIZE", 25, min_val=1, max_val=100)
    concurrency = (
        max_concurrency
        if max_concurrency is not None
        else _env_int("GROQ_SENTIMENT_MAX_CONCURRENCY", 2, min_val=1, max_val=10)
    )
    delay = (
        batch_delay
        if batch_delay is not None
        else _env_float("GROQ_SENTIMENT_BATCH_DELAY_SECONDS", 1.0, min_val=0.0, max_val=30.0)
    )

    batches = [(start, texts[start : start + bsize]) for start in range(0, len(texts), bsize)]
    outcome = BatchSentimentOutcome(total_requested=len(texts))

    async with httpx.AsyncClient(timeout=60) as client:
        for group_idx in range(0, len(batches), concurrency):
            group = batches[group_idx : group_idx + concurrency]
            results = await asyncio.gather(
                *(process_sentiment_batch(client, b_texts, api_key) for _, b_texts in group),
                return_exceptions=True,
            )
            for (start, b_texts), res in zip(group, results):
                if isinstance(res, Exception):
                    status_code = getattr(res, "status_code", 502)
                    outcome.failed_batches.append(
                        {
                            "start_index": start,
                            "end_index": start + len(b_texts),
                            "count": len(b_texts),
                            "status_code": status_code,
                            "error": str(res),
                        }
                    )
                else:
                    for offset, pred in enumerate(res):
                        outcome.predictions.append(
                            {
                                "index": start + offset,
                                "text": b_texts[offset],
                                "label": pred["label"],
                                "score": pred["score"],
                            }
                        )
            if group_idx + concurrency < len(batches) and delay > 0:
                await asyncio.sleep(delay)

    if not outcome.predictions and outcome.failed_batches:
        first_err = outcome.failed_batches[0]
        if first_err.get("status_code") == 429:
            raise GroqRateLimitError(first_err["error"], status_code=429, retryable=True)
        raise GroqAPIError(first_err["error"], status_code=first_err.get("status_code", 502), retryable=False)

    return outcome
