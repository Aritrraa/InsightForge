import uuid
import time
import logging
import asyncio
from typing import List
from sqlalchemy.orm import Session
from orchestration.state import ExecutionPlan, ToolRunRecord, ExecutionState
from tools.registry import registry
from tools.base import ToolRequest, ToolResult
from database.models import Step, ToolRun
from orchestration.evidence_builder import EvidenceBuilder

logger = logging.getLogger(__name__)

class ToolExecutor:
    def __init__(self, db: Session):
        self.db = db
        self.evidence_builder = EvidenceBuilder(db)

    async def execute_plan(self, state: ExecutionState) -> ExecutionState:
        if not state.execution_plan or not state.execution_plan.steps:
            state.status = "COMPLETED"
            return state
            
        state.status = "EXECUTING"
        
        # Bounded concurrency: max 3 tools in parallel
        semaphore = asyncio.Semaphore(3)
        
        async def _execute_step_safe(plan_step):
            async with semaphore:
                return await self.execute_single_step(state, plan_step)
                
        tasks = [_execute_step_safe(step) for step in state.execution_plan.steps]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for idx, res in enumerate(results):
            if isinstance(res, Exception):
                logger.error(f"Tool execution threw unexpected exception: {res}")
                state.tool_runs.append(ToolRunRecord(
                    tool_run_id=str(uuid.uuid4()),
                    tool_id=state.execution_plan.steps[idx].tool_id,
                    status="failed",
                    error_message=str(res)
                ))
            else:
                state.tool_runs.extend(res)
                for tr in res:
                    state.evidence_ids.extend(tr.evidence_ids)
                    
        # Check partial/failure
        failed_count = sum(1 for t in state.tool_runs if t.status == "failed")
        success_count = sum(1 for t in state.tool_runs if t.status == "completed")
        
        if failed_count > 0:
            if success_count > 0:
                state.status = "PARTIAL"
            else:
                state.status = "FAILED"
                state.errors.append("All tools failed to execute.")
        else:
            state.status = "COLLECTING_EVIDENCE" # Transitioning to next conceptual phase
            
        return state

    async def execute_single_step(self, state: ExecutionState, plan_step) -> List[ToolRunRecord]:
        records = []
        import datetime
        
        # 1. Persist Step in DB
        db_step = Step(
            investigation_id=uuid.UUID(state.investigation_id),
            execution_id=uuid.UUID(state.execution_id) if getattr(state, "execution_id", None) else None,
            sequence_order=state.current_step_index,
            step_type="tool_execution",
            status="running",
            started_at=datetime.datetime.utcnow()
        )
        self.db.add(db_step)
        self.db.flush()
        
        tool = registry.get_tool(plan_step.tool_id)
        if not tool:
            tr = ToolRun(
                step_id=db_step.id,
                investigation_id=uuid.UUID(state.investigation_id),
                tool_id=plan_step.tool_id,
                status="failed",
                error_metadata={"error": "Tool not found in registry"}
            )
            self.db.add(tr)
            self.db.commit()
            records.append(ToolRunRecord(tool_run_id=str(tr.id), tool_id=plan_step.tool_id, status="failed", error_message="Tool not found"))
            return records
            
        req = ToolRequest(
            investigation_id=uuid.UUID(state.investigation_id),
            user_id=uuid.UUID(state.user_id),
            source_refs=[uuid.UUID(s) for s in plan_step.source_ids],
            query=state.query,
            normalized_parameters=plan_step.parameters
        )
        
        db_tr = ToolRun(
            step_id=db_step.id,
            investigation_id=uuid.UUID(state.investigation_id),
            tool_id=tool.tool_id,
            status="running",
            input_json=req.model_dump(mode="json")
        )
        self.db.add(db_tr)
        self.db.commit()
        
        start_time = time.time()
        
        try:
            # 2. Execute Tool
            result: ToolResult = await tool.execute(req)
            
            # 3. Handle Result
            db_tr.status = result.status
            db_tr.completed_at = datetime.datetime.utcnow() 
            db_tr.latency_ms = int((time.time() - start_time) * 1000)
            
            if result.status == "failed":
                db_tr.error_metadata = {"error": result.safe_error_information}
            elif isinstance(result.structured_output, dict) and result.structured_output.get("warnings"):
                state.warnings.extend(str(w) for w in result.structured_output["warnings"])
                
            self.db.commit()
            
            # 4. Generate Evidence
            evidence_ids = []
            if result.status == "completed":
                evidence_ids = self.evidence_builder.build_from_tool_result(state.investigation_id, str(db_tr.id), result)
                
            records.append(ToolRunRecord(
                tool_run_id=str(db_tr.id),
                tool_id=tool.tool_id,
                status=result.status,
                result_payload=result.structured_output,
                error_message=result.safe_error_information,
                evidence_ids=evidence_ids
            ))
            
        except Exception as e:
            logger.error(f"Tool {tool.tool_id} threw unhandled exception: {e}", exc_info=True)
            db_tr.status = "failed"
            db_tr.error_metadata = {"error": f"Unhandled exception: {str(e)}"}
            db_tr.latency_ms = int((time.time() - start_time) * 1000)
            self.db.commit()
            
            records.append(ToolRunRecord(
                tool_run_id=str(db_tr.id),
                tool_id=tool.tool_id,
                status="failed",
                error_message=str(e)
            ))
            
        # Update step
        db_step.status = "completed"
        self.db.commit()
        
        return records
