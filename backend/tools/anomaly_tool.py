import uuid
from typing import Dict, Any, List
import pandas as pd
import numpy as np
import asyncio
from sqlalchemy.orm import Session
from database.models import UploadedFile
from database.connection import SessionLocal
from utils.dataframe_loader import load_df
from .base import BaseTool, ToolRequest, ToolResult

def _run_iso_sync(X_scaled, contamination):
    from sklearn.ensemble import IsolationForest
    iso = IsolationForest(contamination=contamination, n_estimators=100, random_state=42, n_jobs=-1)
    preds = iso.fit_predict(X_scaled)
    scores = iso.score_samples(X_scaled)
    return preds, scores

def _safe(v):
    if isinstance(v, float) and (np.isnan(v) or np.isinf(v)):
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return round(float(v), 4)
    return str(v) if not isinstance(v, (int, str, bool, float, type(None))) else v

class AnomalyTool(BaseTool):
    tool_id = "anomaly_detection"
    version = "1.0"
    purpose = "Detect outliers in numerical datasets"
    supported_source_types = ["csv", "excel"]
    capabilities = ["anomaly_detection", "outlier_analysis"]

    async def execute(self, request: ToolRequest) -> ToolResult:
        if not request.source_refs:
            return ToolResult(status="failed", safe_error_information="No source provided for Anomaly Tool.")
        
        params = request.normalized_parameters or {}
        contamination = params.get("contamination", 0.05)
        feature_cols = params.get("feature_columns")
        
        evidence_candidates = []
        structured_outputs = []
        errors = []
        
        with SessionLocal() as db:
            for file_uuid in request.source_refs:
                file_record = db.query(UploadedFile).filter(UploadedFile.id == file_uuid).first()
                if not file_record or file_record.file_type not in self.supported_source_types:
                    continue
                    
                try:
                    ft = file_record.file_type.value if hasattr(file_record.file_type, "value") else str(file_record.file_type)
                    df = load_df(file_record.file_path, ft)
                    
                    if len(df) > 5000:
                        df = df.sample(n=5000, random_state=42)

                    fcols = feature_cols
                    if not fcols:
                        fcols = df.select_dtypes(include=[np.number]).columns.tolist()
                    
                    if not fcols:
                        errors.append(f"Source {file_uuid} error: No numeric columns found.")
                        continue
                        
                    X = df[fcols].fillna(df[fcols].median())
                    from sklearn.preprocessing import StandardScaler
                    X_scaled = StandardScaler().fit_transform(X)
                    
                    preds, scores = await asyncio.to_thread(_run_iso_sync, X_scaled, contamination)
                    df["_is_anomaly"] = preds == -1
                    df["_score"] = scores
                    anomaly_df = df[df["_is_anomaly"]].sort_values("_score").head(50)
                    
                    anomalies = []
                    for idx, row in anomaly_df.iterrows():
                        rec = {col: _safe(row[col]) for col in fcols}
                        rec["row_index"] = int(idx)
                        rec["anomaly_score"] = round(float(row["_score"]), 4)
                        anomalies.append(rec)
                        
                    total, count = len(df), int(df["_is_anomaly"].sum())
                    result_data = {
                        "source_id": str(file_uuid),
                        "total_records": total,
                        "anomaly_count": count,
                        "anomaly_pct": round(count/total*100, 2),
                        "anomalies": anomalies,
                        "feature_columns": fcols,
                        "contamination": contamination
                    }
                    
                    evidence_candidates.append({
                        "evidence_type": "anomaly_result",
                        "source_id": str(file_uuid),
                        "location_json": {"features": fcols},
                        "content_excerpt": f"Detected {count} anomalies out of {total} records in {file_record.original_name}."
                    })
                    structured_outputs.append(result_data)
                except Exception as e:
                    errors.append(f"Source {file_uuid} anomaly detection failed: {e}")
                    
        if not evidence_candidates:
            err_msg = " | ".join(errors) if errors else "Anomaly detection failed for all sources."
            return ToolResult(status="failed", safe_error_information=err_msg)
            
        return ToolResult(
            status="completed",
            structured_output={"executions": structured_outputs},
            evidence_candidates=evidence_candidates
        )
