from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from fastapi.responses import StreamingResponse
import asyncio
import uuid
import json

from database.connection import get_db
from database.models import Execution, User, Step, ToolRun
from auth.auth_handler import get_current_user

router = APIRouter(prefix="/executions", tags=["sse"])

async def event_generator(execution_id: uuid.UUID):
    # This is a simple polling-based SSE implementation for Phase 3.
    # In a real distributed system, we'd use a Pub/Sub queue.
    # We poll the Execution table and yield events.
    from database.connection import SessionLocal
    last_status = None
    last_step = None
    
    while True:
        db = SessionLocal()
        try:
            execution = db.query(Execution).filter(Execution.id == execution_id).first()
            if not execution:
                break
                
            current_status = execution.status
            
            # execution_started
            if last_status is None and current_status != "RECEIVED":
                yield f"event: execution_started\ndata: {json.dumps({'execution_id': str(execution.id)})}\n\n"
                
            # step transitions
            if current_status != last_status and last_status is not None:
                event_type = f"execution_{current_status.lower()}"
                yield f"event: {event_type}\ndata: {json.dumps({'execution_id': str(execution.id), 'status': current_status})}\n\n"
                
            last_status = current_status
            
            if current_status in ["COMPLETED", "FAILED", "PARTIAL"]:
                break
        finally:
            db.close()
            
        await asyncio.sleep(2) # polling interval

async def get_current_user_sse(
    token: str = None,
    db: Session = Depends(get_db)
) -> User:
    if not token:
        raise HTTPException(status_code=401, detail="Token missing")
    from auth.auth_handler import decode_token, get_user_by_id
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401)
    user = get_user_by_id(db, payload.get("sub"))
    if not user:
        raise HTTPException(status_code=401)
    return user

@router.get("/{execution_id}/events")
async def get_execution_events(
    execution_id: uuid.UUID,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user_sse)
):
    execution = db.query(Execution).filter(
        Execution.id == execution_id,
        Execution.user_id == current_user.id
    ).first()
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
        
    return StreamingResponse(
        event_generator(execution_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive"
        }
    )
