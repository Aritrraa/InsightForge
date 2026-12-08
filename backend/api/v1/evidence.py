from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import uuid

from database.connection import get_db
from database.models import Investigation, Evidence, Finding, User
from auth.auth_handler import get_current_user
from api.v1.schemas import EvidenceResponse, FindingResponse

router = APIRouter(prefix="/investigations", tags=["evidence", "findings"])

@router.get("/{investigation_id}/evidence", response_model=List[EvidenceResponse])
def list_evidence(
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
        
    evidence_list = db.query(Evidence).filter(
        Evidence.investigation_id == investigation_id
    ).all()
    
    return evidence_list

@router.get("/{investigation_id}/findings", response_model=List[FindingResponse])
def list_findings(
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
        
    findings = db.query(Finding).filter(
        Finding.investigation_id == investigation_id
    ).all()
    
    # We need to populate evidence_ids
    results = []
    for f in findings:
        f_resp = FindingResponse.from_orm(f)
        f_resp.evidence_ids = [link.evidence_id for link in f.evidence_links]
        results.append(f_resp)
        
    return results

@router.get("/findings/{finding_id}", response_model=FindingResponse)
def get_finding(
    finding_id: uuid.UUID,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    finding = db.query(Finding).join(Investigation).filter(
        Finding.id == finding_id,
        Investigation.user_id == current_user.id
    ).first()
    
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")
        
    f_resp = FindingResponse.from_orm(finding)
    f_resp.evidence_ids = [link.evidence_id for link in finding.evidence_links]
    return f_resp
    