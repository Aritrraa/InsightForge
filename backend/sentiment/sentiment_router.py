from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
import pandas as pd
import os
import uuid

from database.connection import get_db
from database.models import User, UploadedFile, SentimentResult, APIKey
from auth.auth_handler import get_current_user
from utils.encryption import decrypt_key

router = APIRouter(prefix="/api/sentiment", tags=["Sentiment"])
from utils.rate_limiter import limiter

def _get_key(db, user_id, provider):
    import os
    key = db.query(APIKey).filter(APIKey.user_id == user_id, APIKey.provider == provider, APIKey.is_active == True).first()
    if not key:
        env_key = os.getenv(f"DEFAULT_{provider.upper()}_API_KEY", "")
        if not env_key:
            raise HTTPException(status_code=400, detail=f"No {provider} API key found. Add one in Settings to use Sentiment Analysis.")
        return env_key
    return decrypt_key(key.encrypted_key)

from providers.llm.groq_resilience import (
    GroqAPIError,
    GroqRateLimitError,
    process_sentiment_batch,
    run_groq_sentiment_batches,
)


async def _process_batch(c, batch, api_key):
    return await process_sentiment_batch(c, batch, api_key)


async def _run_groq_sentiment_async(texts: list, api_key: str):
    return await run_groq_sentiment_batches(texts, api_key)

class SentimentRequest(BaseModel):
    file_id: str
    text_column: str
    max_rows: int = 500

@router.post("/run")
@limiter.limit("5/minute")
async def run_sentiment(request: Request, req: SentimentRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        file_uuid = uuid.UUID(req.file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file ID format")
    f = db.query(UploadedFile).filter(UploadedFile.id == file_uuid, UploadedFile.user_id == current_user.id).first()
    if not f:
        raise HTTPException(status_code=404, detail="File not found")
    df = _load_df(f)
    if req.text_column not in df.columns:
        raise HTTPException(status_code=400, detail=f"Column not found: {req.text_column}")
    texts = df[req.text_column].dropna().astype(str).tolist()[:req.max_rows]
    if not texts:
        raise HTTPException(status_code=400, detail=f"Column '{req.text_column}' has no non-empty rows to analyze")
    api_key = _get_key(db, current_user.id, "groq")
    try:
        outcome = await _run_groq_sentiment_async(texts, api_key)
    except GroqRateLimitError as exc:
        raise HTTPException(status_code=429, detail=exc.message) from exc
    except GroqAPIError as exc:
        raise HTTPException(status_code=exc.status_code if 400 <= exc.status_code < 600 else 502, detail=exc.message) from exc

    results = outcome.predictions
    labels = [r["label"].upper() for r in results]
    positive = labels.count("POSITIVE")
    negative = labels.count("NEGATIVE")
    neutral = len(labels) - positive - negative
    total = len(labels)
    sample = [{"text": r["text"][:200], "label": labels[i], "score": round(r["score"], 3)}
              for i, r in enumerate(results[:100])]
    configured_model = f"groq:{os.getenv('GROQ_MODEL', 'qwen/qwen3.8-27b')}"
    sr = SentimentResult(id=uuid.uuid4(), user_id=current_user.id, file_id=f.id,
                         model_used=configured_model,
                         text_column=req.text_column, total_reviews=total,
                         positive_count=positive, neutral_count=neutral, negative_count=negative,
                         positive_pct=round(positive/total*100,1) if total else 0.0,
                         neutral_pct=round(neutral/total*100,1) if total else 0.0,
                         negative_pct=round(negative/total*100,1) if total else 0.0,
                         sample_results=sample)
    db.add(sr)
    db.commit()
    return {"id": str(sr.id), "total_reviews": total,
            "positive": {"count": positive, "pct": sr.positive_pct},
            "neutral": {"count": neutral, "pct": sr.neutral_pct},
            "negative": {"count": negative, "pct": sr.negative_pct},
            "sample_results": sample[:20], "model": sr.model_used,
            "partial": outcome.partial, "failed_count": outcome.failed_count,
            "warnings": outcome.warnings}

@router.post("/analyze-text")
@limiter.limit("5/minute")
async def analyze_text(request: Request, text: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    api_key = _get_key(db, current_user.id, "groq")
    try:
        outcome = await _run_groq_sentiment_async([text[:512]], api_key)
    except GroqRateLimitError as exc:
        raise HTTPException(status_code=429, detail=exc.message) from exc
    except GroqAPIError as exc:
        raise HTTPException(status_code=exc.status_code if 400 <= exc.status_code < 600 else 502, detail=exc.message) from exc
    result = outcome.predictions[0]
    return {"text": text[:200], "label": result["label"], "score": round(result["score"], 3)}

@router.get("/history")
def get_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = db.query(SentimentResult).filter(SentimentResult.user_id == current_user.id)\
              .order_by(SentimentResult.created_at.desc()).limit(20).all()
    return [{"id": str(r.id), "text_column": r.text_column, "total_reviews": r.total_reviews,
             "positive_pct": r.positive_pct, "neutral_pct": r.neutral_pct,
             "negative_pct": r.negative_pct, "created_at": r.created_at.isoformat()} for r in rows]

def _load_df(f):
    from utils.dataframe_loader import load_df
    return load_df(f.file_path, f.file_type)

