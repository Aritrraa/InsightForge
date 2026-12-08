from pydantic import BaseModel, Field, UUID4
from typing import List, Optional, Any, Dict
from datetime import datetime

class InvestigationCreate(BaseModel):
    title: str = Field(..., description="Title of the investigation")
    summary: Optional[str] = None

class InvestigationResponse(BaseModel):
    id: UUID4
    title: str
    status: str
    summary: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        orm_mode = True

class SourceAttach(BaseModel):
    source_id: UUID4

class InvestigationSourceResponse(BaseModel):
    investigation_id: UUID4
    source_id: UUID4
    role_label: Optional[str] = None
    is_active: bool
    attached_at: datetime
    
    class Config:
        orm_mode = True

class QuerySubmit(BaseModel):
    query: str
    provider: str = "groq" # default to free tier
    idempotency_key: Optional[str] = None

class ExecutionResponse(BaseModel):
    id: UUID4
    investigation_id: UUID4
    status: str
    query: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    warnings: Optional[List[str]] = None
    error_metadata: Optional[Dict[str, Any]] = None
    finding_id: Optional[UUID4] = None
    
    class Config:
        orm_mode = True

class StepResponse(BaseModel):
    id: UUID4
    step_type: str
    status: str
    sequence_order: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    class Config:
        orm_mode = True

class ToolRunResponse(BaseModel):
    id: UUID4
    step_id: UUID4
    tool_id: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    
    class Config:
        orm_mode = True

class EvidenceResponse(BaseModel):
    id: UUID4
    evidence_type: str
    content_excerpt: Optional[str] = None
    location_json: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    class Config:
        orm_mode = True

class FindingResponse(BaseModel):
    id: UUID4
    title: Optional[str] = None
    body: str
    status: str
    created_at: datetime
    evidence_ids: List[UUID4] = []
    
    class Config:
        orm_mode = True
