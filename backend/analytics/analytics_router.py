from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import pandas as pd
import numpy as np
import asyncio
import logging

from database.connection import get_db
from database.models import User, UploadedFile
from auth.auth_handler import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

# --- Response Models ---
class KPIItem(BaseModel):
    label: str
    value: float
    format: str
    mean: Optional[float] = None

class TrendChart(BaseModel):
    title: str
    x: List[str]
    y: List[float]
    x_label: str
    y_label: str

class DistributionChart(BaseModel):
    column: str
    bins: List[float]
    counts: List[int]

class CategoricalChart(BaseModel):
    column: str
    labels: List[str]
    values: List[int]

class ColumnsInfo(BaseModel):
    numeric: List[str]
    categorical: List[str]
    datetime: List[str]

class DashboardResponse(BaseModel):
    file_name: str
    row_count: int
    column_count: int
    data_quality_score: Optional[float] = None
    kpis: List[KPIItem]
    trend_chart: Optional[TrendChart] = None
    distributions: List[DistributionChart]
    categorical_charts: List[CategoricalChart]
    columns: ColumnsInfo

# --- Synchronous Processing Functions (To be run in thread pool) ---
def _load_df_sync(file_path, file_type):
    from utils.dataframe_loader import load_df
    return load_df(file_path, file_type)

def _find_date_cols_sync(df):
    cols = []
    for col in df.columns:
        if any(k in col.lower() for k in ["date","time","month","year"]):
            try:
                pd.to_datetime(df[col].dropna().head(5))
                cols.append(col)
            except Exception:
                logger.warning(f"Failed to parse potential date column: {col}", exc_info=True)
    return cols

def _kpis_sync(df, numeric_cols):
    kpis = [KPIItem(label="Total Records", value=len(df), format="number")]
    for col in numeric_cols[:4]:
        kpis.append(KPIItem(
            label=f"Total {col}", 
            value=round(float(df[col].sum()), 2),
            mean=round(float(df[col].mean()), 2),
            format="currency" if any(k in col.lower() for k in ["revenue","sales","price","amount"]) else "number"
        ))
    return kpis

def _trend_sync(df, date_cols, numeric_cols) -> Optional[TrendChart]:
    if not date_cols or not numeric_cols:
        return None
    try:
        dc, vc = date_cols[0], numeric_cols[0]
        df[dc] = pd.to_datetime(df[dc])
        grouped = df.groupby(df[dc].dt.to_period("M"))[vc].sum().reset_index()
        grouped[dc] = grouped[dc].astype(str)
        return TrendChart(
            title=f"{vc} over time", 
            x=grouped[dc].tolist(),
            y=[round(float(v), 2) for v in grouped[vc].tolist()],
            x_label=dc, 
            y_label=vc
        )
    except Exception:
        logger.warning("Failed to generate trend chart", exc_info=True)
        return None

def _distributions_sync(df, numeric_cols) -> List[DistributionChart]:
    charts = []
    for col in numeric_cols:
        try:
            hist, bins = np.histogram(df[col].dropna(), bins=20)
            charts.append(DistributionChart(
                column=col, 
                bins=[round(float(b), 2) for b in bins[:-1]],
                counts=[int(h) for h in hist]
            ))
        except Exception:
            logger.warning(f"Failed to generate distribution for {col}", exc_info=True)
    return charts

def _cat_charts_sync(df) -> List[CategoricalChart]:
    charts = []
    for col in df.select_dtypes(include=["object"]).columns[:3]:
        try:
            counts = df[col].value_counts().head(10)
            charts.append(CategoricalChart(
                column=col, 
                labels=counts.index.tolist(), 
                values=counts.values.tolist()
            ))
        except Exception:
            logger.warning(f"Failed to generate categorical chart for {col}", exc_info=True)
    return charts

def _generate_dashboard_sync(f: UploadedFile) -> DashboardResponse:
    df = _load_df_sync(f.file_path, f.file_type)
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    date_cols = _find_date_cols_sync(df)
    
    return DashboardResponse(
        file_name=f.original_name, 
        row_count=len(df),
        column_count=len(df.columns), 
        data_quality_score=f.data_quality_score,
        kpis=_kpis_sync(df, numeric_cols),
        trend_chart=_trend_sync(df, date_cols, numeric_cols),
        distributions=_distributions_sync(df, numeric_cols[:4]),
        categorical_charts=_cat_charts_sync(df),
        columns=ColumnsInfo(
            numeric=numeric_cols,
            categorical=df.select_dtypes(include=["object"]).columns.tolist(),
            datetime=date_cols,
        )
    )

def _generate_kpis_only_sync(f: UploadedFile) -> List[KPIItem]:
    df = _load_df_sync(f.file_path, f.file_type)
    return _kpis_sync(df, df.select_dtypes(include=[np.number]).columns.tolist())

# --- Async Endpoints ---
@router.get("/dashboard/{file_id}", response_model=DashboardResponse)
async def get_dashboard(file_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import uuid
    try:
        file_uuid = uuid.UUID(file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file ID format")
    f = db.query(UploadedFile).filter(UploadedFile.id == file_uuid, UploadedFile.user_id == current_user.id).first()
    if not f:
        raise HTTPException(status_code=404, detail="File not found")
        
    # Execute heavily CPU-bound pandas aggregations in background thread
    return await asyncio.to_thread(_generate_dashboard_sync, f)

@router.get("/kpis/{file_id}", response_model=List[KPIItem])
async def get_kpis(file_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import uuid
    try:
        file_uuid = uuid.UUID(file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file ID format")
    f = db.query(UploadedFile).filter(UploadedFile.id == file_uuid, UploadedFile.user_id == current_user.id).first()
    if not f:
        raise HTTPException(status_code=404, detail="File not found")
        
    # Execute heavily CPU-bound pandas aggregations in background thread
    return await asyncio.to_thread(_generate_kpis_only_sync, f)
