import pytest
import uuid
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from database.connection import SessionLocal
from database.models import User, Investigation, UploadedFile, InvestigationSource, Step, ToolRun, Evidence, Finding, FindingEvidence, Report

@pytest.fixture
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()

def test_investigation_crud(db_session):
    u = User(email=f"{uuid.uuid4()}@test.com", name="Test", hashed_password="X")
    db_session.add(u)
    db_session.commit()
    
    # Create
    inv = Investigation(user_id=u.id, title="Test Inv")
    db_session.add(inv)
    db_session.commit()
    
    # Read
    inv_fetched = db_session.query(Investigation).filter(Investigation.id == inv.id).first()
    assert inv_fetched is not None
    assert inv_fetched.title == "Test Inv"
    
    # Update
    inv_fetched.status = "archived"
    db_session.commit()
    
    inv_fetched2 = db_session.query(Investigation).filter(Investigation.id == inv.id).first()
    assert inv_fetched2.status == "archived"
    
    # Delete
    db_session.delete(inv_fetched2)
    db_session.commit()
    assert db_session.query(Investigation).filter(Investigation.id == inv.id).first() is None

def test_investigation_ownership_isolation(db_session):
    u1 = User(email=f"{uuid.uuid4()}@test.com", name="U1", hashed_password="X")
    u2 = User(email=f"{uuid.uuid4()}@test.com", name="U2", hashed_password="X")
    db_session.add_all([u1, u2])
    db_session.commit()
    
    inv1 = Investigation(user_id=u1.id, title="Inv1")
    db_session.add(inv1)
    db_session.commit()
    
    # U2 cannot access U1's investigation
    assert db_session.query(Investigation).filter(Investigation.id == inv1.id, Investigation.user_id == u2.id).first() is None

def test_source_attachment_and_uniqueness(db_session):
    u = User(email=f"{uuid.uuid4()}@test.com", name="U1", hashed_password="X")
    db_session.add(u)
    db_session.commit()
    
    inv = Investigation(user_id=u.id, title="Inv")
    src = UploadedFile(user_id=u.id, original_name="a.csv", stored_name="b", file_type="csv", file_path="x")
    db_session.add_all([inv, src])
    db_session.commit()
    
    link = InvestigationSource(investigation_id=inv.id, source_id=src.id)
    db_session.add(link)
    db_session.commit()
    
    assert len(inv.sources) == 1
    
    # Test uniqueness
    link2 = InvestigationSource(investigation_id=inv.id, source_id=src.id)
    db_session.add(link2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

def test_step_toolrun_evidence_persistence(db_session):
    u = User(email=f"{uuid.uuid4()}@test.com", name="Test", hashed_password="X")
    db_session.add(u)
    db_session.commit()
    
    inv = Investigation(user_id=u.id)
    db_session.add(inv)
    db_session.commit()
    
    step = Step(investigation_id=inv.id, step_type="tool_execution")
    db_session.add(step)
    db_session.commit()
    
    tr = ToolRun(step_id=step.id, investigation_id=inv.id, tool_id="test_tool", input_json={"a": 1})
    db_session.add(tr)
    db_session.commit()
    
    ev = Evidence(investigation_id=inv.id, tool_run_id=tr.id, evidence_type="test")
    db_session.add(ev)
    db_session.commit()
    
    # Validate relationships
    assert len(step.tool_runs) == 1
    assert len(tr.evidence) == 1

def test_finding_evidence_relationships(db_session):
    u = User(email=f"{uuid.uuid4()}@test.com", name="Test", hashed_password="X")
    db_session.add(u)
    db_session.commit()
    inv = Investigation(user_id=u.id)
    db_session.add(inv)
    db_session.flush() # ensure inv.id is populated
    ev = Evidence(investigation_id=inv.id, evidence_type="test")
    db_session.add(ev)
    db_session.commit()
    
    find = Finding(investigation_id=inv.id, body="Insight!")
    db_session.add(find)
    db_session.commit()
    
    fe = FindingEvidence(finding_id=find.id, evidence_id=ev.id)
    db_session.add(fe)
    db_session.commit()
    
    assert find.evidence_links[0].evidence.id == ev.id

def test_report_model_exists(db_session):
    u = User(email=f"{uuid.uuid4()}@test.com", name="Test", hashed_password="X")
    db_session.add(u)
    db_session.commit()
    
    rep = Report(user_id=u.id, title="Test Report")
    db_session.add(rep)
    db_session.commit()
    assert rep.id is not None
