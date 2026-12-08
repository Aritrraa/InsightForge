from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
import pandas as pd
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

async def _process_batch(c, batch, api_key):
    prompt = "Analyze sentiment (POSITIVE, NEGATIVE, or NEUTRAL) for the following texts. Return ONLY a JSON object with a key 'results' mapping to an array of objects: {'label': string, 'score': float}. Maintain the exact order.\n\nTexts:\n"
    for t in batch:
        prompt += f"- {t[:200]}\n"
        
    payload = {
        "model": os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
        "response_format": {"type": "json_object"}
    }
    
    try:
        r = await c.post("https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=payload)
        
        if r.status_code != 200:
            import logging
            logging.error(f"Groq API Error {r.status_code}: {r.text}")
            return [{"label": "NEUTRAL", "score": 0.0} for _ in batch]
            
        data = r.json()
        import json
        content = json.loads(data["choices"][0]["message"]["content"])
        batch_results = content.get("results", [])
        
        while len(batch_results) < len(batch):
            batch_results.append({"label": "NEUTRAL", "score": 0.5})
            
        return batch_results[:len(batch)]
    except Exception as e:
        import logging
        logging.error(f"Sentiment parsing failed: {e}")
        return [{"label": "NEUTRAL", "score": 0.0} for _ in batch]

async def _run_groq_sentiment_async(texts: list, api_key: str) -> list:
    import httpx, asyncio
    results = []
    # Process in batches of 50 to prevent hitting the 30 Req/Min Groq Free Tier limit
    batch_size = 50
    async with httpx.AsyncClient(timeout=60) as c:
        tasks = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            tasks.append(_process_batch(c, batch, api_key))
            
        # Run 5 batches concurrently max to prevent 429
        for i in range(0, len(tasks), 5):
            chunk = tasks[i:i+5]
            chunk_results = await asyncio.gather(*chunk)
            for res in chunk_results:
                results.extend(res)
            # Sleep briefly between chunk execution
            await asyncio.sleep(1)
            
    return results

class SentimentRequest(BaseModel):
    file_id: str
    text_column: str
    max_rows: int = 500

@router.post("/run")
@limiter.limit("5/minute")
async def run_sentiment(request: Request, req: SentimentRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import uuid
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
    api_key = _get_key(db, current_user.id, "groq")
    results = await _run_groq_sentiment_async(texts, api_key)
    labels = [r["label"].upper() for r in results]
    positive = labels.count("POSITIVE")
    negative = labels.count("NEGATIVE")
    neutral = len(labels) - positive - negative
    total = len(labels)
    sample = [{"text": texts[i][:200], "label": labels[i], "score": round(results[i]["score"], 3)}
              for i in range(min(100, total))]
    sr = SentimentResult(id=uuid.uuid4(), user_id=current_user.id, file_id=f.id,
                         model_used="groq-llama-3.1-8b-instant",
                         text_column=req.text_column, total_reviews=total,
                         positive_count=positive, neutral_count=neutral, negative_count=negative,
                         positive_pct=round(positive/total*100,1),
                         neutral_pct=round(neutral/total*100,1),
                         negative_pct=round(negative/total*100,1),
                         sample_results=sample)
    db.add(sr)
    db.commit()
    return {"id": str(sr.id), "total_reviews": total,
            "positive": {"count": positive, "pct": sr.positive_pct},
            "neutral": {"count": neutral, "pct": sr.neutral_pct},
            "negative": {"count": negative, "pct": sr.negative_pct},
            "sample_results": sample[:20], "model": sr.model_used}

@router.post("/analyze-text")
@limiter.limit("5/minute")
async def analyze_text(request: Request, text: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    api_key = _get_key(db, current_user.id, "groq")
    results = await _run_groq_sentiment_async([text[:512]], api_key)
    result = results[0]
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

