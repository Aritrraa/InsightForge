import uuid
import json
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from tools.base import ToolResult
from database.models import Evidence

class EvidenceBuilder:
    def __init__(self, db: Session):
        self.db = db
        
    def build_from_tool_result(self, investigation_id: str, tool_run_id: str, result: ToolResult) -> List[str]:
        evidence_ids = []
        
        for candidate in result.evidence_candidates:
            ev = Evidence(
                investigation_id=uuid.UUID(investigation_id),
                tool_run_id=uuid.UUID(tool_run_id),
                source_id=uuid.UUID(candidate.get("source_id")) if candidate.get("source_id") else None,
                evidence_type=candidate.get("evidence_type", "generic"),
                content_excerpt=candidate.get("content_excerpt"),
                artifact_reference=json.dumps(candidate.get("artifact_reference")) if candidate.get("artifact_reference") else None,
                location_json=candidate.get("location_json"),
                metadata_json=candidate.get("metadata_json"),
            )
            self.db.add(ev)
            self.db.flush()
            evidence_ids.append(str(ev.id))
            
        self.db.commit()
        return evidence_ids
