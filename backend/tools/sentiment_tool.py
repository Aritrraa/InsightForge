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

from providers.llm.groq_resilience import (
    BatchSentimentOutcome,
    GroqAPIError,
    process_sentiment_batch,
    run_groq_sentiment_batches,
)

logger = logging.getLogger(__name__)

async def _process_batch(c, batch, api_key):
    return await process_sentiment_batch(c, batch, api_key)

async def _run_groq_sentiment_async(texts: list, api_key: str):
    return await run_groq_sentiment_batches(texts, api_key)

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
                    raw_out = await _run_groq_sentiment_async(texts, api_key)
                    if isinstance(raw_out, BatchSentimentOutcome):
                        results = raw_out.predictions
                        partial = raw_out.partial
                        failed_batches = raw_out.failed_batches
                        batch_warnings = raw_out.warnings
                    else:
                        results = raw_out
                        partial = False
                        failed_batches = []
                        batch_warnings = []

                    labels = [r["label"].upper() for r in results]
                    positive = labels.count("POSITIVE")
                    negative = labels.count("NEGATIVE")
                    neutral = len(labels) - positive - negative
                    total = len(labels)

                    sample = [
                        {"text": (r.get("text") if isinstance(r, dict) and "text" in r else texts[i])[:200], "label": labels[i], "score": round(r["score"], 3)}
                        for i, r in enumerate(results[:100])
                    ]

                    result_data = {
                        "source_id": str(file_uuid),
                        "total_reviews": total,
                        "positive_count": positive,
                        "neutral_count": neutral,
                        "negative_count": negative,
                        "positive_pct": round(positive/total*100, 1) if total else 0,
                        "neutral_pct": round(neutral/total*100, 1) if total else 0,
                        "negative_pct": round(negative/total*100, 1) if total else 0,
                        "sample_results": sample,
                        "partial": partial,
                        "failed_batches": failed_batches,
                        "warnings": batch_warnings,
                    }

                    excerpt = f"Analyzed {total} reviews in {file_record.original_name}. {result_data['positive_pct']}% POSITIVE, {result_data['negative_pct']}% NEGATIVE."
                    if partial and batch_warnings:
                        excerpt += f" WARNING: {batch_warnings[0]}"

                    evidence_candidates.append({
                        "evidence_type": "sentiment_result",
                        "source_id": str(file_uuid),
                        "location_json": {"column": chosen_col, "partial": partial},
                        "content_excerpt": excerpt,
                    })
                    structured_outputs.append(result_data)
                except GroqAPIError as e:
                    errors.append(f"Source {file_uuid} Groq API error ({e.status_code}): {e.message}")
                except Exception as e:
                    errors.append(f"Source {file_uuid} sentiment analysis failed: {e}")

        if not evidence_candidates:
            err_msg = " | ".join(errors) if errors else "Sentiment analysis failed for all sources."
            return ToolResult(status="failed", safe_error_information=err_msg)

        all_warnings = []
        for out in structured_outputs:
            all_warnings.extend(out.get("warnings") or [])

        return ToolResult(
            status="completed",
            structured_output={"executions": structured_outputs, "partial": any(o.get("partial") for o in structured_outputs), "warnings": all_warnings},
            evidence_candidates=evidence_candidates
        )
