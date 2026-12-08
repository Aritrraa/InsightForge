import uuid
from typing import Dict, Any, List
import pandas as pd
from sqlalchemy.orm import Session
from database.models import UploadedFile, APIKey
from database.connection import SessionLocal
from utils.dataframe_loader import load_df
from utils.encryption import decrypt_key
from .base import BaseTool, ToolRequest, ToolResult
import httpx
import asyncio
import json
import logging
import os

logger = logging.getLogger(__name__)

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
            logger.error(f"Groq API Error {r.status_code}: {r.text}")
            return [{"label": "NEUTRAL", "score": 0.0} for _ in batch]
            
        data = r.json()
        content = json.loads(data["choices"][0]["message"]["content"])
        batch_results = content.get("results", [])
        
        while len(batch_results) < len(batch):
            batch_results.append({"label": "NEUTRAL", "score": 0.5})
            
        return batch_results[:len(batch)]
    except Exception as e:
        logger.error(f"Sentiment parsing failed: {e}")
        return [{"label": "NEUTRAL", "score": 0.0} for _ in batch]

async def _run_groq_sentiment_async(texts: list, api_key: str) -> list:
    results = []
    batch_size = 50
    async with httpx.AsyncClient(timeout=60) as c:
        tasks = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            tasks.append(_process_batch(c, batch, api_key))
            
        for i in range(0, len(tasks), 5):
            chunk = tasks[i:i+5]
            chunk_results = await asyncio.gather(*chunk)
            for res in chunk_results:
                results.extend(res)
            await asyncio.sleep(1)
            
    return results

class SentimentTool(BaseTool):
    tool_id = "sentiment_analysis"
    version = "1.0"
    purpose = "Analyze sentiment of textual data in structured datasets"
    supported_source_types = ["csv", "excel"]
    capabilities = ["sentiment_analysis", "nlp", "text_classification"]

    async def execute(self, request: ToolRequest) -> ToolResult:
        if not request.source_refs:
            return ToolResult(status="failed", safe_error_information="No source provided for Sentiment Tool.")
        
        params = request.normalized_parameters or {}
        text_column = params.get("text_column")
        max_rows = params.get("max_rows", 500)
        
        evidence_candidates = []
        structured_outputs = []
        errors = []
        
        with SessionLocal() as db:
            key = db.query(APIKey).filter(APIKey.user_id == request.user_id, APIKey.provider == "groq", APIKey.is_active == True).first()
            api_key = decrypt_key(key.encrypted_key) if key else os.getenv("DEFAULT_GROQ_API_KEY")
            
            if not api_key:
                return ToolResult(status="failed", safe_error_information="Missing API key for Groq.")
                
            for file_uuid in request.source_refs:
                file_record = db.query(UploadedFile).filter(UploadedFile.id == file_uuid).first()
                if not file_record or file_record.file_type not in self.supported_source_types:
                    continue
                    
                try:
                    ft = file_record.file_type.value if hasattr(file_record.file_type, "value") else str(file_record.file_type)
                    df = load_df(file_record.file_path, ft)
                    
                    chosen_col = text_column
                    if not chosen_col:
                        # Auto-detect text column
                        lower_cols = {str(c).lower(): c for c in df.columns}
                        for cand in ["customer_feedback", "feedback", "review", "reviews", "comment", "comments", "text", "description", "notes", "message"]:
                            for lc, orig in lower_cols.items():
                                if cand in lc:
                                    chosen_col = orig
                                    break
                            if chosen_col:
                                break
                        if not chosen_col:
                            str_cols = df.select_dtypes(include=["object", "string"]).columns
                            if len(str_cols) > 0:
                                chosen_col = max(str_cols, key=lambda c: df[c].astype(str).str.len().mean())

                    if not chosen_col or chosen_col not in df.columns:
                        errors.append(f"Source {file_uuid} error: No suitable text column found for sentiment analysis.")
                        continue
                        
                    texts = df[chosen_col].dropna().astype(str).tolist()[:max_rows]
                    results = await _run_groq_sentiment_async(texts, api_key)
                    
                    labels = [r["label"].upper() for r in results]
                    positive = labels.count("POSITIVE")
                    negative = labels.count("NEGATIVE")
                    neutral = len(labels) - positive - negative
                    total = len(labels)
                    
                    sample = [{"text": texts[i][:200], "label": labels[i], "score": round(results[i]["score"], 3)}
                              for i in range(min(100, total))]
                              
                    result_data = {
                        "source_id": str(file_uuid),
                        "total_reviews": total,
                        "positive_count": positive,
                        "neutral_count": neutral,
                        "negative_count": negative,
                        "positive_pct": round(positive/total*100, 1) if total else 0,
                        "neutral_pct": round(neutral/total*100, 1) if total else 0,
                        "negative_pct": round(negative/total*100, 1) if total else 0,
                        "sample_results": sample
                    }
                    
                    evidence_candidates.append({
                        "evidence_type": "sentiment_result",
                        "source_id": str(file_uuid),
                        "location_json": {"column": text_column},
                        "content_excerpt": f"Analyzed {total} reviews in {file_record.original_name}. {result_data['positive_pct']}% POSITIVE, {result_data['negative_pct']}% NEGATIVE."
                    })
                    structured_outputs.append(result_data)
                except Exception as e:
                    errors.append(f"Source {file_uuid} sentiment analysis failed: {e}")
                    
        if not evidence_candidates:
            err_msg = " | ".join(errors) if errors else "Sentiment analysis failed for all sources."
            return ToolResult(status="failed", safe_error_information=err_msg)
            
        return ToolResult(
            status="completed",
            structured_output={"executions": structured_outputs},
            evidence_candidates=evidence_candidates
        )
