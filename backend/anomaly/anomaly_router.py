from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
import pandas as pd
import numpy as np
import uuid

from database.connection import get_db
from database.models import User, UploadedFile, AnomalyResult
from auth.auth_handler import get_current_user

router = APIRouter(prefix="/api/anomaly", tags=["Anomaly"])
from utils.rate_limiter import limiter

class AnomalyRequest(BaseModel):
    file_id: str
    feature_columns: Optional[List[str]] = None
    contamination: float = 0.05

def _run_iso_sync(X_scaled, contamination):
    from sklearn.ensemble import IsolationForest
    iso = IsolationForest(contamination=contamination, n_estimators=100, random_state=42, n_jobs=-1)
    preds = iso.fit_predict(X_scaled)
    scores = iso.score_samples(X_scaled)
    return preds, scores

@router.post("/run")
@limiter.limit("5/minute")
async def run_anomaly(request: Request, req: AnomalyRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import uuid
    try:
        file_uuid = uuid.UUID(req.file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file ID format")
    f = db.query(UploadedFile).filter(UploadedFile.id == file_uuid, UploadedFile.user_id == current_user.id).first()
    if not f:
        raise HTTPException(status_code=404, detail="File not found")
    df = _load_df(f)


    # Downsample for Free-Tier CPU mitigation
    if len(df) > 5000:
        df = df.sample(n=5000, random_state=42)

    feature_cols = req.feature_columns or df.select_dtypes(include=[np.number]).columns.tolist()
    if not feature_cols:
        raise HTTPException(status_code=400, detail="No numeric columns found")
    X = df[feature_cols].fillna(df[feature_cols].median())
    from sklearn.preprocessing import StandardScaler
    import asyncio
    X_scaled = StandardScaler().fit_transform(X)
    preds, scores = await asyncio.to_thread(_run_iso_sync, X_scaled, req.contamination)
    df["_is_anomaly"] = preds == -1
    df["_score"] = scores
    anomaly_df = df[df["_is_anomaly"]].sort_values("_score").head(50)
    anomalies = []
    for idx, row in anomaly_df.iterrows():
        rec = {col: _safe(row[col]) for col in feature_cols}
        rec["row_index"] = int(idx)
        rec["anomaly_score"] = round(float(row["_score"]), 4)
        anomalies.append(rec)
    total, count = len(df), int(df["_is_anomaly"].sum())
    ar = AnomalyResult(id=uuid.uuid4(), user_id=current_user.id, file_id=f.id,
                       total_records=total, anomaly_count=count,
                       anomaly_pct=round(count/total*100, 2),
                       anomalies=anomalies, feature_columns=feature_cols,
                       contamination=req.contamination)
    db.add(ar)
    db.commit()
    return {"id": str(ar.id), "total_records": total, "anomaly_count": count,
            "anomaly_pct": ar.anomaly_pct, "anomalies": anomalies[:20],
            "feature_columns": feature_cols}

@router.get("/history")
def get_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = db.query(AnomalyResult).filter(AnomalyResult.user_id == current_user.id)\
              .order_by(AnomalyResult.created_at.desc()).limit(20).all()
    return [{"id": str(r.id), "total_records": r.total_records, "anomaly_count": r.anomaly_count,
             "anomaly_pct": r.anomaly_pct, "feature_columns": r.feature_columns,
             "created_at": r.created_at.isoformat()} for r in rows]

def _load_df(f):
    from utils.dataframe_loader import load_df
    return load_df(f.file_path, f.file_type)


def _safe(v):
    if isinstance(v, float) and (np.isnan(v) or np.isinf(v)):
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return round(float(v), 4)
    return str(v) if not isinstance(v, (int, str, bool, float, type(None))) else v
