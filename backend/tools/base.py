from typing import Dict, Any, List, Optional
from pydantic import BaseModel
import uuid

class ToolRequest(BaseModel):
    investigation_id: uuid.UUID
    user_id: uuid.UUID
    source_refs: List[uuid.UUID]
    query: str
    normalized_parameters: Optional[Dict[str, Any]] = None
    execution_limits: Optional[Dict[str, Any]] = None

class ToolResult(BaseModel):
    status: str  # "completed", "failed", "partial"
    structured_output: Optional[Dict[str, Any]] = None
    evidence_candidates: Optional[List[Dict[str, Any]]] = None
    warnings: Optional[List[str]] = None
    metrics: Optional[Dict[str, Any]] = None
    safe_error_information: Optional[str] = None

class BaseTool:
    tool_id: str
    version: str
    purpose: str
    supported_source_types: List[str]
    capabilities: List[str]

    async def execute(self, request: ToolRequest) -> ToolResult:
        raise NotImplementedError("Tools must implement the execute method")
