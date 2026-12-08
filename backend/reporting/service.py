from sqlalchemy.orm import Session
import uuid
from datetime import datetime

from database.models import Report
from .schemas import ReportCreate
from .assembler import ReportAssembler
from .pdf_renderer import PDFRenderer
from .excel_renderer import ExcelRenderer
from .csv_renderer import CSVRenderer
import hashlib
import json
from .storage import get_report_storage

class ReportService:
    def __init__(self, db: Session):
        self.db = db
        self.storage = get_report_storage()
        
    def _compute_fingerprint(self, investigation_id: str, format: str, doc: 'ReportDocument') -> str:
        # Fingerprint based on Investigation ID, Format, and explicit included state
        exec_ids = sorted([str(ex.id) for ex in doc.executions])
        ev_ids = sorted([str(ev.id) for ev in doc.all_evidence])
        state = {
            "inv": str(investigation_id),
            "fmt": format,
            "execs": exec_ids,
            "evs": ev_ids
        }
        return hashlib.sha256(json.dumps(state).encode()).hexdigest()
        
    def generate_report(self, investigation_id: str, user_id: str, request: ReportCreate) -> Report:
        assembler = ReportAssembler(self.db)
        doc = assembler.assemble(investigation_id)
        
        fingerprint = self._compute_fingerprint(investigation_id, request.format, doc)
        
        # Check for duplicate
        existing = self.db.query(Report).filter(
            Report.investigation_id == uuid.UUID(investigation_id),
            Report.report_type == request.format,
            Report.status == "COMPLETED"
        ).all()
        
        for r in existing:
            if r.configuration and r.configuration.get("fingerprint") == fingerprint:
                return r # Skip duplicate generation
                
        # Create PENDING record
        cfg = request.dict()
        cfg["fingerprint"] = fingerprint
        cfg["execution_ids"] = [str(ex.id) for ex in doc.executions]
        cfg["evidence_ids"] = [str(ev.id) for ev in doc.all_evidence]
        
        report = Report(
            investigation_id=uuid.UUID(investigation_id),
            user_id=uuid.UUID(user_id),
            title=request.title or "Investigation Report",
            report_type=request.format,
            status="GENERATING",
            configuration=cfg
        )
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        
        try:
            if request.format == "pdf":
                file_bytes = PDFRenderer.render(doc)
                ext = "pdf"
            elif request.format == "excel":
                file_bytes = ExcelRenderer.render(doc)
                ext = "xlsx"
            elif request.format == "csv":
                file_bytes = CSVRenderer.render(doc)
                ext = "csv"
            else:
                raise ValueError("Unsupported format")
                
            file_path = self.storage.save(str(report.id), file_bytes, ext, user_id=user_id)
                
            report.file_path = file_path
            report.file_size = len(file_bytes)
            report.status = "COMPLETED"
            report.completed_at = datetime.utcnow()
            
        except Exception as e:
            report.status = "FAILED"
            report.generation_error = str(e)
            report.completed_at = datetime.utcnow()
            
        self.db.commit()
        self.db.refresh(report)
        return report
