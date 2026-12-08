from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import uuid

from database.connection import get_db
from database.models import Investigation, InvestigationSource, UploadedFile, User
from auth.auth_handler import get_current_user
from api.v1.schemas import InvestigationCreate, InvestigationResponse, SourceAttach, InvestigationSourceResponse

router = APIRouter(prefix="/investigations", tags=["investigations"])

@router.post("/", response_model=InvestigationResponse, status_code=status.HTTP_201_CREATED)
def create_investigation(
    req: InvestigationCreate, 
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    inv = Investigation(
        user_id=current_user.id,
        title=req.title,
        summary=req.summary
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return inv

@router.get("/", response_model=List[InvestigationResponse])
def list_investigations(
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    invs = db.query(Investigation).filter(
        Investigation.user_id == current_user.id,
        Investigation.status != "archived"
    ).order_by(Investigation.created_at.desc()).all()
    return invs

@router.get("/{investigation_id}", response_model=InvestigationResponse)
def get_investigation(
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
    return inv

@router.patch("/{investigation_id}", response_model=InvestigationResponse)
def update_investigation(
    investigation_id: uuid.UUID,
    req: InvestigationCreate,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    inv = db.query(Investigation).filter(
        Investigation.id == investigation_id,
        Investigation.user_id == current_user.id
    ).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
    
    inv.title = req.title
    if req.summary is not None:
        inv.summary = req.summary
    
    db.commit()
    db.refresh(inv)
    return inv

@router.delete("/{investigation_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_investigation(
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
    
    inv.status = "archived"
    db.commit()
    return None

@router.post("/{investigation_id}/sources", response_model=InvestigationSourceResponse)
def attach_source(
    investigation_id: uuid.UUID,
    req: SourceAttach,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    inv = db.query(Investigation).filter(
        Investigation.id == investigation_id,
        Investigation.user_id == current_user.id
    ).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
        
    source_file = db.query(UploadedFile).filter(
        UploadedFile.id == req.source_id,
        UploadedFile.user_id == current_user.id
    ).first()
    if not source_file:
        raise HTTPException(status_code=404, detail="Source file not found or unauthorized")
        
    existing = db.query(InvestigationSource).filter(
        InvestigationSource.investigation_id == investigation_id,
        InvestigationSource.source_id == req.source_id
    ).first()
    
    if existing:
        return existing
        
    inv_source = InvestigationSource(
        investigation_id=investigation_id,
        source_id=req.source_id
    )
    db.add(inv_source)
    db.commit()
    db.refresh(inv_source)
    return inv_source

@router.get("/{investigation_id}/sources", response_model=List[InvestigationSourceResponse])
def list_sources(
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
        
    sources = db.query(InvestigationSource).filter(
        InvestigationSource.investigation_id == investigation_id,
        InvestigationSource.is_active == True
    ).all()
    return sources

@router.delete("/{investigation_id}/sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def detach_source(
    investigation_id: uuid.UUID,
    source_id: uuid.UUID,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    inv = db.query(Investigation).filter(
        Investigation.id == investigation_id,
        Investigation.user_id == current_user.id
    ).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
        
    inv_source = db.query(InvestigationSource).filter(
        InvestigationSource.investigation_id == investigation_id,
        InvestigationSource.source_id == source_id
    ).first()
    
    if not inv_source:
        raise HTTPException(status_code=404, detail="Source not attached to investigation")
        
    inv_source.is_active = False
    db.commit()
    return None
