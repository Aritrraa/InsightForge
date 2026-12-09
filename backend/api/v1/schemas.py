from pydantic import BaseModel, ConfigDict, Field, UUID4, model_validator
from typing import List, Optional, Any, Dict, Tuple
from datetime import datetime
import json


def parse_finding_body(body: Optional[str]) -> Tuple[str, List[str], Optional[str]]:
    """Extract structured summary, key points, and limitations from finding text."""
    if not body:
        return "", [], None

    raw = body.strip()
    if raw.startswith("{"):
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                summary = str(data.get("summary") or "").strip()
                kps = data.get("key_points") or data.get("key_findings") or []
                key_points = [str(k).strip() for k in kps if str(k).strip()] if isinstance(kps, list) else []
                limitations = data.get("limitations")
                return summary, key_points, str(limitations).strip() if limitations else None
        except Exception:
            pass

    summary_lines: List[str] = []
    key_points: List[str] = []
    limitation_lines: List[str] = []
    section: Optional[str] = None

    for line in raw.splitlines():
        stripped = line.strip()
        lower = stripped.lower()
        if lower.startswith("**summary**:"):
            section = "summary"
            val = stripped.split(":", 1)[1].strip()
            if val:
                summary_lines.append(val)
        elif lower.startswith("**key findings**:"):
            section = "key_points"
            val = stripped.split(":", 1)[1].strip()
            if val:
                key_points.append(val.lstrip("-* ").strip())
        elif lower.startswith("**limitations**:"):
            section = "limitations"
            val = stripped.split(":", 1)[1].strip()
            if val:
                limitation_lines.append(val)
        elif stripped:
            if section == "key_points" and stripped.startswith(("-", "*")):
                key_points.append(stripped.lstrip("-* ").strip())
            elif section == "summary":
                summary_lines.append(stripped)
            elif section == "limitations":
                limitation_lines.append(stripped)
            elif section == "key_points":
                key_points.append(stripped)
            else:
                summary_lines.append(stripped)

    summary = " ".join(summary_lines).strip()
    limitations = " ".join(limitation_lines).strip() or None
    if not summary and not key_points:
        summary = raw
    return summary, key_points, limitations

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
    
    model_config = ConfigDict(from_attributes=True)

class SourceAttach(BaseModel):
    source_id: UUID4

class InvestigationSourceResponse(BaseModel):
    investigation_id: UUID4
    source_id: UUID4
    role_label: Optional[str] = None
    is_active: bool
    attached_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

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
    
    model_config = ConfigDict(from_attributes=True)

class StepResponse(BaseModel):
    id: UUID4
    step_type: str
    status: str
    sequence_order: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)

class ToolRunResponse(BaseModel):
    id: UUID4
    step_id: UUID4
    tool_id: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)

class EvidenceResponse(BaseModel):
    id: UUID4
    investigation_id: UUID4
    source_id: Optional[UUID4] = None
    tool_run_id: Optional[UUID4] = None
    source_name: Optional[str] = None
    tool_used: Optional[str] = None
    evidence_type: str
    content_excerpt: Optional[str] = None
    location_json: Optional[Dict[str, Any]] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class FindingResponse(BaseModel):
    id: UUID4
    investigation_id: Optional[UUID4] = None
    title: Optional[str] = None
    body: str
    summary: str = ""
    key_points: List[str] = Field(default_factory=list)
    limitations: Optional[str] = None
    status: str
    created_at: datetime
    evidence_ids: List[UUID4] = Field(default_factory=list)

    @model_validator(mode="after")
    def _populate_structured_fields(self) -> "FindingResponse":
        if not self.summary and not self.key_points and self.body:
            summary, key_points, limitations = parse_finding_body(self.body)
            self.summary = summary
            self.key_points = key_points
            if not self.limitations:
                self.limitations = limitations
        return self

    model_config = ConfigDict(from_attributes=True)
