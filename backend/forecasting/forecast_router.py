from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
import pandas as pd
import numpy as np
import uuid

from database.connection import get_db
from database.models import User, UploadedFile, ForecastResult
from auth.auth_handler import get_current_user

router = APIRouter(prefix="/api/forecast", tags=["Forecasting"])

class ForecastRequest(BaseModel):
    file_id: str
    date_column: str
    target_column: str
    periods: int = 30
    model: str = "xgboost"

@router.post("/run")
async def run_forecast(req: ForecastRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import uuid
    from services.forecast_service import run_forecast_model
    
    try:
        file_uuid = uuid.UUID(req.file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file ID format")
    f = db.query(UploadedFile).filter(UploadedFile.id == file_uuid, UploadedFile.user_id == current_user.id).first()
    if not f:
        raise HTTPException(status_code=404, detail="File not found")
    df = _load_df(f)
    if req.date_column not in df.columns:
        raise HTTPException(status_code=400, detail=f"Column '{req.date_column}' not found")
    if req.target_column not in df.columns:
        raise HTTPException(status_code=400, detail=f"Column '{req.target_column}' not found")
        
    # Downsample for Free-Tier CPU mitigation (keep last 5000 rows for time series)
    if len(df) > 5000:
        df = df.tail(5000).copy()

    forecast_data, metrics = await run_forecast_model(
        df, req.date_column, req.target_column, req.periods, req.model
    )

    fr = ForecastResult(id=uuid.uuid4(), user_id=current_user.id, file_id=f.id,
                        model_used=req.model, date_column=req.date_column,
                        target_column=req.target_column, forecast_periods=req.periods,
                        forecast_data=forecast_data, metrics=metrics)
    db.add(fr)
    db.commit()
    return {"id": str(fr.id), "model": req.model, "forecast_data": forecast_data, "metrics": metrics}

@router.get("/history")
def get_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = db.query(ForecastResult).filter(ForecastResult.user_id == current_user.id)\
              .order_by(ForecastResult.created_at.desc()).limit(20).all()
    return [{"id": str(r.id), "model_used": r.model_used, "date_column": r.date_column,
             "target_column": r.target_column, "metrics": r.metrics,
             "created_at": r.created_at.isoformat()} for r in rows]

@router.get("/{forecast_id}")
def get_forecast(forecast_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import uuid
    try:
        forecast_uuid = uuid.UUID(forecast_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid forecast ID format")
    r = db.query(ForecastResult).filter(ForecastResult.id == forecast_uuid, ForecastResult.user_id == current_user.id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Not found")
    return {"id": str(r.id), "model_used": r.model_used, "forecast_data": r.forecast_data,
            "metrics": r.metrics, "created_at": r.created_at.isoformat()}

def _load_df(f):
    from utils.dataframe_loader import load_df
    return load_df(f.file_path, f.file_type)

# Forecast models moved to services/forecast_service.py
