from pydantic import BaseModel, UUID4, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

class ReportCreate(BaseModel):
    format: str = Field(..., description="pdf, excel, csv")
    title: Optional[str] = None
    include_sections: Optional[List[str]] = None
    include_charts: bool = True
    include_evidence_appendix: bool = True

class ReportResponse(BaseModel):
    id: UUID4
    investigation_id: UUID4
    title: str
    report_type: str
    status: str
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    generation_error: Optional[str] = None
    
    class Config:
        orm_mode = True

# Internal structures for Assembler
class AssemblerEvidence(BaseModel):
    id: UUID4
    evidence_type: str
    content_excerpt: Optional[str] = None
    location_json: Optional[Any] = None
    metadata_json: Optional[Any] = None
    source_name: Optional[str] = None
    tool_run_id: Optional[UUID4] = None

class AssemblerFinding(BaseModel):
    id: UUID4
    title: Optional[str] = None
    body: str
    evidence_links: List[AssemblerEvidence] = []
    
class AssemblerExecution(BaseModel):
    id: UUID4
    query: str
    status: str
    finding: Optional[AssemblerFinding] = None
    started_at: datetime
    failed_tools: List[str] = []
    
class ReportDocument(BaseModel):
    investigation_id: UUID4
    title: str
    summary: Optional[str] = None
    created_at: datetime
    sources: List[Dict[str, Any]] = []
    executions: List[AssemblerExecution] = []
    all_evidence: List[AssemblerEvidence] = []
