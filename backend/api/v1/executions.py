from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid
import datetime
import logging

logger = logging.getLogger(__name__)

from database.connection import get_db
from database.models import Investigation, InvestigationSource, UploadedFile, User, Execution, Step, ToolRun, Evidence, Finding
from auth.auth_handler import get_current_user
from api.v1.schemas import QuerySubmit, ExecutionResponse, StepResponse, ToolRunResponse, EvidenceResponse, FindingResponse
from orchestration.graph import run_investigation
from utils.encryption import decrypt_key
import os

router = APIRouter(tags=["executions"])

async def background_execute_investigation(
    provider: str, 
    api_key: str, 
    investigation_id: str, 
    user_id: str, 
    query: str, 
    authorized_sources: List[str],
    execution_id: str
):
    from database.connection import SessionLocal
    db = SessionLocal()
    try:
        # Run graph
        state = await run_investigation(
            db=db,
            provider=provider,
            api_key=api_key,
            investigation_id=investigation_id,
            user_id=user_id,
            query=query,
            authorized_sources=authorized_sources,
            execution_id=execution_id
        )
        
        # Update execution state
        execution = db.query(Execution).filter(Execution.id == uuid.UUID(execution_id)).first()
        if execution:
            execution.status = state.status
            execution.completed_at = datetime.datetime.utcnow()
            if state.finding_id:
                execution.finding_id = uuid.UUID(state.finding_id)
            if state.warnings:
                execution.warnings = state.warnings
            if state.errors:
                execution.error_metadata = {"errors": state.errors}
            db.commit()
    except Exception as e:
        logger.error(f"Investigation {investigation_id} execution {execution_id} failed: {e}")
        try:
            execution = db.query(Execution).filter(Execution.id == uuid.UUID(execution_id)).first()
            if execution:
                execution.status = "FAILED"
                execution.error_metadata = {"errors": [str(e)]}
                execution.completed_at = datetime.datetime.utcnow()
                db.commit()
        except Exception as update_err:
            logger.error(f"Failed to update execution {execution_id} to FAILED: {update_err}")
    finally:
        db.close()


@router.post("/investigations/{investigation_id}/queries", response_model=ExecutionResponse)
async def submit_query(
    investigation_id: uuid.UUID,
    req: QuerySubmit,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    inv = db.query(Investigation).filter(
        Investigation.id == investigation_id,
        Investigation.user_id == current_user.id
    ).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")

    from providers.llm.factory import validate_llm_provider
    try:
        provider_norm = validate_llm_provider(req.provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
        
    # Concurrency limit check
    active_executions = db.query(Execution).filter(
        Execution.user_id == current_user.id,
        Execution.status.in_(["RECEIVED", "PLANNING", "RUNNING"])
    ).count()
    if active_executions >= 3:
        raise HTTPException(
            status_code=429, 
            detail="You have reached the maximum number of concurrent executions."
        )
        
    sources = db.query(InvestigationSource).filter(
        InvestigationSource.investigation_id == investigation_id,
        InvestigationSource.is_active == True
    ).all()
    source_ids = [str(s.source_id) for s in sources]
    
    # Resolve active API key
    from utils.encryption import decrypt_key
    import os
    api_key_record = next((k for k in current_user.api_keys if k.provider == provider_norm and k.is_active), None)
    resolved_api_key = ""
    if api_key_record:
        try:
            resolved_api_key = decrypt_key(api_key_record.encrypted_key)
        except Exception as e:
            logger.warning(f"Failed to decrypt user API key: {e}")
    if not resolved_api_key:
        if provider_norm == "groq":
            resolved_api_key = os.getenv("DEFAULT_GROQ_API_KEY", "")
        elif provider_norm == "gemini":
            resolved_api_key = os.getenv("DEFAULT_GEMINI_API_KEY", "")
    
    # Idempotency check
    if req.idempotency_key:
        existing = db.query(Execution).filter(
            Execution.user_id == current_user.id,
            Execution.idempotency_key == req.idempotency_key
        ).first()
        if existing:
            return existing

    # Create execution record
    execution = Execution(
        investigation_id=investigation_id,
        user_id=current_user.id,
        query=req.query,
        status="RECEIVED",
        idempotency_key=req.idempotency_key
    )
    db.add(execution)
    db.commit()
    db.refresh(execution)
    
    background_tasks.add_task(
        background_execute_investigation,
        provider=provider_norm,
        api_key=resolved_api_key,
        investigation_id=str(investigation_id),
        user_id=str(current_user.id),
        query=req.query,
        authorized_sources=source_ids,
        execution_id=str(execution.id)
    )
    
    return execution

@router.post("/executions/{execution_id}/retry", response_model=ExecutionResponse)
async def retry_execution(
    execution_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    exec_record = db.query(Execution).filter(
        Execution.id == execution_id,
        Execution.user_id == current_user.id
    ).first()
    if not exec_record:
        raise HTTPException(status_code=404, detail="Execution not found")

    # To preserve history but allow retry, we clone the old execution into a new one.
    new_execution = Execution(
        investigation_id=exec_record.investigation_id,
        user_id=exec_record.user_id,
        query=exec_record.query,
        status="RECEIVED",
        idempotency_key=f"retry-{uuid.uuid4()}" # invalidate idempotency for retries
    )
    db.add(new_execution)
    db.commit()
    db.refresh(new_execution)

    sources = db.query(InvestigationSource).filter(
        InvestigationSource.investigation_id == exec_record.investigation_id,
        InvestigationSource.is_active == True
    ).all()
    source_ids = [str(s.source_id) for s in sources]

    retry_provider = "groq"
    retry_key_record = next((k for k in current_user.api_keys if k.provider == retry_provider and k.is_active), None)
    retry_api_key = ""
    if retry_key_record:
        try:
            retry_api_key = decrypt_key(retry_key_record.encrypted_key)
        except Exception:
            pass
    if not retry_api_key:
        retry_api_key = os.getenv("DEFAULT_GROQ_API_KEY", "")

    background_tasks.add_task(
        background_execute_investigation,
        provider=retry_provider,
        api_key=retry_api_key,
        investigation_id=str(exec_record.investigation_id),
        user_id=str(current_user.id),
        query=new_execution.query,
        authorized_sources=source_ids,
        execution_id=str(new_execution.id)
    )
    
    return new_execution

@router.get("/investigations/{investigation_id}/executions", response_model=List[ExecutionResponse])
def list_investigation_executions(
    investigation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    inv = db.query(Investigation).filter(
        Investigation.id == investigation_id,
        Investigation.user_id == current_user.id
    ).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")

    execs = db.query(Execution).filter(
        Execution.investigation_id == investigation_id
    ).order_by(Execution.started_at.asc()).all()
    return execs

@router.get("/executions/{execution_id}", response_model=ExecutionResponse)
def get_execution(
    execution_id: uuid.UUID,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    exec_record = db.query(Execution).filter(
        Execution.id == execution_id,
        Execution.user_id == current_user.id
    ).first()
    if not exec_record:
        raise HTTPException(status_code=404, detail="Execution not found")
    return exec_record

@router.get("/executions/{execution_id}/steps", response_model=List[StepResponse])
def list_execution_steps(
    execution_id: uuid.UUID,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    exec_record = db.query(Execution).filter(
        Execution.id == execution_id,
        Execution.user_id == current_user.id
    ).first()
    if not exec_record:
        raise HTTPException(status_code=404, detail="Execution not found")
        
    # In Phase 2, step was just tied to investigation. If execution_id wasn't populated yet,
    # we can fallback to finding steps by investigation that started around the same time,
    # or strictly use execution_id.
    steps = db.query(Step).filter(Step.execution_id == execution_id).order_by(Step.sequence_order.asc()).all()
    return steps

@router.get("/executions/{execution_id}/tool_runs", response_model=List[ToolRunResponse])
def list_execution_tool_runs(
    execution_id: uuid.UUID,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    exec_record = db.query(Execution).filter(
        Execution.id == execution_id,
        Execution.user_id == current_user.id
    ).first()
    if not exec_record:
        raise HTTPException(status_code=404, detail="Execution not found")
        
    runs = db.query(ToolRun).join(Step).filter(Step.execution_id == execution_id).all()
    return runs
