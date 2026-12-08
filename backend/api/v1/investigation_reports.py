from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List
import uuid
import os

from database.connection import get_db
from database.models import User, Report, Investigation
from auth.auth_handler import get_current_user
from reporting.schemas import ReportCreate, ReportResponse
from reporting.service import ReportService

router = APIRouter(tags=["investigation_reports"])

import threading

# A lightweight semaphore to bound report generation concurrency
REPORT_SEMAPHORE = threading.Semaphore(2)

@router.post("/investigations/{investigation_id}/reports", response_model=ReportResponse)
def create_investigation_report(
    investigation_id: uuid.UUID,
    req: ReportCreate,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    inv = db.query(Investigation).filter(
        Investigation.id == investigation_id,
        Investigation.user_id == current_user.id
    ).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
        
    service = ReportService(db)
    
    # Try to acquire semaphore without blocking for too long
    acquired = REPORT_SEMAPHORE.acquire(blocking=True, timeout=10.0)
    if not acquired:
        raise HTTPException(status_code=429, detail="Server is currently generating too many reports. Please try again in a few moments.")
        
    try:
        report = service.generate_report(str(investigation_id), str(current_user.id), req)
        return report
    finally:
        REPORT_SEMAPHORE.release()

@router.get("/investigations/{investigation_id}/reports", response_model=List[ReportResponse])
def list_investigation_reports(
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
        
    reports = db.query(Report).filter(
        Report.investigation_id == investigation_id,
        Report.user_id == current_user.id
    ).order_by(Report.created_at.desc()).all()
    
    return reports

@router.get("/reports/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: uuid.UUID,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.user_id == current_user.id
    ).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report

@router.get("/reports/{report_id}/download")
def download_report(
    report_id: uuid.UUID,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.user_id == current_user.id
    ).first()
    
    if not report or report.status != "COMPLETED" or not report.file_path:
        raise HTTPException(status_code=404, detail="Report not available")
        
    from reporting.storage import get_report_storage
    from fastapi import Response
    
    storage = get_report_storage()
    try:
        file_bytes = storage.load(report.file_path)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Report file missing from storage")
        
    return Response(
        content=file_bytes,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{report.title}.{report.report_type}"'}
    )
