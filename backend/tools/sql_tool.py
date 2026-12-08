import uuid
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from database.models import UploadedFile
from database.connection import SessionLocal
from services.rag_service import RagService
from .base import BaseTool, ToolRequest, ToolResult

class StructuredSQLTool(BaseTool):
    tool_id = "structured_sql"
    version = "1.0"
    purpose = "Execute read-only SQL queries on structured CSV/Excel datasets"
    supported_source_types = ["csv", "excel"]
    capabilities = ["aggregation", "filtering", "data_extraction", "deterministic_math"]

    async def execute(self, request: ToolRequest) -> ToolResult:
        if not request.source_refs:
            return ToolResult(status="failed", safe_error_information="No source provided for SQL Tool.")
        
        evidence_candidates = []
        structured_outputs = []
        errors = []
        
        with SessionLocal() as db:
            rag_service = RagService(db)
            api_key = None
            provider = "groq"
            for candidate_provider in ["groq", "gemini"]:
                try:
                    candidate_key = rag_service.get_key_from_db(request.user_id, candidate_provider)
                    if candidate_key:
                        api_key = candidate_key
                        provider = candidate_provider
                        break
                except Exception:
                    continue
            
            if not api_key:
                return ToolResult(status="failed", safe_error_information="Missing API Key for SQL Generation (Groq/Gemini)")
                
            for file_uuid in request.source_refs:
                file_record = db.query(UploadedFile).filter(UploadedFile.id == file_uuid).first()
                if not file_record or file_record.file_type not in self.supported_source_types:
                    continue
                    
                columns_info = file_record.columns or []
                try:
                    sql_query, sql_result_str = await rag_service.run_sql_query(
                        file_uuid=file_uuid,
                        query=request.query,
                        columns_info=columns_info,
                        api_key=api_key,
                        provider=provider
                    )
                    
                    if sql_query:
                        evidence_candidates.append({
                            "evidence_type": "sql_result",
                            "source_id": str(file_uuid),
                            "location_json": {"query": sql_query},
                            "content_excerpt": sql_result_str[:2000] if sql_result_str else "No results."
                        })
                        structured_outputs.append({"source": str(file_uuid), "sql_executed": sql_query})
                except Exception as e:
                    errors.append(f"Source {file_uuid} error: {e}")
                    
        if not evidence_candidates:
            err_msg = " | ".join(errors) if errors else "Could not generate valid SQL for any source."
            return ToolResult(status="failed", safe_error_information=err_msg)
            
        return ToolResult(
            status="completed",
            structured_output={"executions": structured_outputs},
            evidence_candidates=evidence_candidates
        )
