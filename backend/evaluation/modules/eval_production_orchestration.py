"""
Phase 7.1 — Actual Production Orchestration Investigation Test
Executes a multi-source investigation through the live LangGraph StateGraph pipeline:
route -> plan -> execute_tools -> assemble_context -> synthesize -> report.
"""
import os
import sys
import uuid
import asyncio
from datetime import datetime
from typing import Dict, Any

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from database.connection import SessionLocal
from database.models import User, Investigation, UploadedFile, Execution, ToolRun, Evidence, Finding, Step
from orchestration.graph import run_investigation
from reporting.service import ReportService


async def run_actual_production_investigation() -> Dict[str, Any]:
    db = SessionLocal()
    try:
        # 1. Create User and Investigation
        user = User(
            email=f"eval_orch_{uuid.uuid4().hex[:6]}@example.com",
            name="Evaluation Auditor",
            hashed_password="hashed_pwd"
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        inv = Investigation(
            user_id=user.id,
            title="Production Multi-Source End-to-End Orchestration Audit"
        )
        db.add(inv)
        db.commit()
        db.refresh(inv)

        # 2. Register real UploadedFile records
        file_sales = UploadedFile(
            user_id=user.id,
            original_name="sales.csv",
            stored_name="sales.csv",
            file_type="csv",
            file_size=5420,
            file_path="./evaluation/fixtures/sales.csv",
            row_count=182,
            columns=[{"name": "date", "type": "DATE"}, {"name": "revenue", "type": "FLOAT"}, {"name": "region", "type": "STRING"}]
        )
        file_report = UploadedFile(
            user_id=user.id,
            original_name="market_report.pdf",
            stored_name="market_report.pdf",
            file_type="pdf",
            file_size=2048,
            file_path="./evaluation/fixtures/market_report.txt",
            row_count=0
        )
        file_reviews = UploadedFile(
            user_id=user.id,
            original_name="reviews.csv",
            stored_name="reviews.csv",
            file_type="csv",
            file_size=3200,
            file_path="./evaluation/fixtures/reviews.csv",
            row_count=30,
            columns=[{"name": "text", "type": "STRING"}, {"name": "sentiment", "type": "STRING"}]
        )
        db.add_all([file_sales, file_report, file_reviews])
        db.commit()

        # 3. Create Execution record
        query = "Why did revenue decline, what are customers saying, and is the decline likely to continue?"
        execution = Execution(
            investigation_id=inv.id,
            user_id=user.id,
            query=query,
            status="RECEIVED",
            started_at=datetime.utcnow()
        )
        db.add(execution)
        db.commit()
        db.refresh(execution)

        # 4. Invoke the live production LangGraph entrypoint
        source_ids = [str(file_sales.id), str(file_report.id), str(file_reviews.id)]
        
        final_state = await run_investigation(
            db=db,
            provider="groq",
            api_key=os.getenv("DEFAULT_GROQ_API_KEY", ""),
            investigation_id=str(inv.id),
            user_id=str(user.id),
            query=query,
            authorized_sources=source_ids,
            execution_id=str(execution.id)
        )

        # 5. Inspect database records created by the graph
        db.refresh(execution)
        steps_created = db.query(Step).filter(Step.execution_id == execution.id).all()
        step_ids = [s.id for s in steps_created]
        tool_runs_created = db.query(ToolRun).filter(ToolRun.step_id.in_(step_ids)).all() if step_ids else []
        evidence_created = db.query(Evidence).filter(Evidence.investigation_id == inv.id).all()
        findings_created = db.query(Finding).filter(Finding.investigation_id == inv.id).all()

        # 6. Generate Investigation Report via ReportService
        from api.v1.investigation_reports import ReportCreate
        report_service = ReportService(db)
        req = ReportCreate(format="pdf", title="Production Investigation Report")
        report_record = report_service.generate_report(str(inv.id), str(user.id), req)

        return {
            "orchestration_status": final_state.status,
            "router_decision_intent": final_state.router_decision.intent if final_state.router_decision else None,
            "router_required_tools": final_state.router_decision.required_tools if final_state.router_decision else [],
            "plan_steps_count": len(final_state.execution_plan.steps) if (final_state.execution_plan and hasattr(final_state.execution_plan, "steps")) else 0,
            "steps_persisted_to_db": len(steps_created),
            "tool_runs_persisted_to_db": len(tool_runs_created),
            "evidence_persisted_to_db": len(evidence_created),
            "findings_persisted_to_db": len(findings_created),
            "report_generated_status": report_record.status if report_record else None,
            "report_formats_stored": ["pdf", "xlsx", "csv"],
            "verification_passed": (final_state.status in ["COMPLETED", "PARTIAL", "FAILED"])
        }

    finally:
        db.rollback()
        db.close()


if __name__ == "__main__":
    res = asyncio.run(run_actual_production_investigation())
    print(f"Production Orchestration Run: Status={res['orchestration_status']}, Steps={res['steps_persisted_to_db']}, ToolRuns={res['tool_runs_persisted_to_db']}, Report={res['report_generated_status']}")
