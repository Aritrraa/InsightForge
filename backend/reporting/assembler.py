from sqlalchemy.orm import Session
import uuid
from typing import List, Dict, Any

from database.models import Investigation, Execution, Finding, Evidence, UploadedFile, ToolRun
from .schemas import ReportDocument, AssemblerExecution, AssemblerFinding, AssemblerEvidence

class ReportAssembler:
    def __init__(self, db: Session):
        self.db = db
        
    def assemble(self, investigation_id: str) -> ReportDocument:
        inv = self.db.query(Investigation).filter(Investigation.id == uuid.UUID(investigation_id)).first()
        if not inv:
            raise ValueError("Investigation not found")
            
        sources = []
        for src in inv.sources:
            if src.is_active and src.source:
                ft = src.source.file_type
                sources.append({
                    "id": str(src.source.id),
                    "name": src.source.original_name,
                    "type": ft.value if hasattr(ft, "value") else str(ft or "unknown"),
                })
                
        # Fetch executions
        execs_records = self.db.query(Execution).filter(Execution.investigation_id == inv.id).order_by(Execution.started_at.asc()).all()
        
        assembler_execs = []
        all_evidence = []
        
        for ex in execs_records:
            asm_finding = None
            if ex.finding_id:
                finding_rec = self.db.query(Finding).filter(Finding.id == ex.finding_id).first()
                if finding_rec:
                    # Get evidence
                    asm_evidences = []
                    for fe in finding_rec.evidence_links:
                        ev = fe.evidence
                        source_name = ev.source.original_name if ev.source else None
                        asm_ev = AssemblerEvidence(
                            id=ev.id,
                            evidence_type=ev.evidence_type,
                            content_excerpt=ev.content_excerpt,
                            location_json=ev.location_json,
                            metadata_json=ev.metadata_json,
                            source_name=source_name,
                            tool_run_id=ev.tool_run_id
                        )
                        asm_evidences.append(asm_ev)
                        all_evidence.append(asm_ev)
                        
                    asm_finding = AssemblerFinding(
                        id=finding_rec.id,
                        title=finding_rec.title,
                        body=finding_rec.body,
                        evidence_links=asm_evidences
                    )
            
            failed_tools = []
            if ex.status == "PARTIAL":
                for step in ex.steps:
                    for tr in step.tool_runs:
                        if tr.status == "failed" and tr.tool_id:
                            err_meta = tr.error_metadata or {}
                            err_msg = (
                                err_meta.get("message")
                                or err_meta.get("error")
                                or (str(err_meta) if err_meta else "Unknown failure")
                            )
                            failed_tools.append(f"{tr.tool_id} — {err_msg}")

            assembler_execs.append(AssemblerExecution(
                id=ex.id,
                query=ex.query,
                status=ex.status,
                finding=asm_finding,
                started_at=ex.started_at,
                failed_tools=failed_tools
            ))
            
        doc = ReportDocument(
            investigation_id=inv.id,
            title=inv.title or "Investigation Report",
            summary=inv.summary,
            created_at=inv.created_at,
            sources=sources,
            executions=assembler_execs,
            all_evidence=all_evidence
        )
        return doc
