import uuid
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from database.models import UploadedFile
from database.connection import SessionLocal
from services.forecast_service import run_forecast_model
from utils.dataframe_loader import load_df
from .base import BaseTool, ToolRequest, ToolResult

class ForecastTool(BaseTool):
    tool_id = "forecast"
    version = "1.0"
    purpose = "Generate time-series predictions on structured datasets"
    supported_source_types = ["csv", "excel"]
    capabilities = ["forecasting", "predictive_modeling", "trend_analysis"]

    async def execute(self, request: ToolRequest) -> ToolResult:
        if not request.source_refs:
            return ToolResult(status="failed", safe_error_information="No source provided for Forecast Tool.")
        
        params = request.normalized_parameters or {}
        date_col = params.get("date_col")
        target_col = params.get("target_col")
        periods = params.get("periods", 7)
        model_type = params.get("model", "xgboost")
        
        if not date_col or not target_col:
            return ToolResult(status="failed", safe_error_information="Missing 'date_col' or 'target_col' parameters.")
            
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
                    
                    forecast_data, metrics = await run_forecast_model(
                        df, date_col, target_col, periods, model_type
                    )
                    
                    evidence_candidates.append({
                        "evidence_type": "forecast_result",
                        "source_id": str(file_uuid),
                        "location_json": {"model": model_type, "periods": periods, "target": target_col},
                        "content_excerpt": f"Forecast generated successfully for {file_record.original_name}. Metrics: {metrics}. Next {periods} periods predicted."
                    })
                    
                    structured_outputs.append({
                        "source_id": str(file_uuid),
                        "forecast_data": forecast_data,
                        "metrics": metrics
                    })
                except Exception as e:
                    errors.append(f"Source {file_uuid} forecast failed: {e}")
                    
        if not evidence_candidates:
            err_msg = " | ".join(errors) if errors else "Forecast failed for all sources."
            return ToolResult(status="failed", safe_error_information=err_msg)
            
        return ToolResult(
            status="completed",
            structured_output={"executions": structured_outputs},
            evidence_candidates=evidence_candidates
        )
