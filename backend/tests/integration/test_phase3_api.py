import pytest
from fastapi.testclient import TestClient
from main import app
from database.connection import get_db, SessionLocal
import uuid
from database.models import User, Investigation, UploadedFile, InvestigationSource, Execution
from auth.auth_handler import create_access_token

client = TestClient(app)

@pytest.fixture(scope="module")
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture(scope="module")
def auth_headers(db_session):
    u = User(email=f"{uuid.uuid4()}@test.com", name="Test", hashed_password="X")
    db_session.add(u)
    db_session.commit()
    token = create_access_token({"sub": str(u.id)})
    return {"Authorization": f"Bearer {token}"}, u

def test_investigation_crud(auth_headers, db_session):
    headers, user = auth_headers
    
    # Create Investigation
    res = client.post("/api/v1/investigations", headers=headers, json={"title": "My Inv"})
    assert res.status_code == 201
    inv_id = res.json()["id"]
    
    # Attach source
    f = UploadedFile(id=uuid.uuid4(), user_id=user.id, original_name="test.csv", stored_name="test.csv", file_path="x", file_type="csv")
    db_session.add(f)
    db_session.commit()
    
    res = client.post(f"/api/v1/investigations/{inv_id}/sources", headers=headers, json={"source_id": str(f.id)})
    assert res.status_code == 200
    
    # Query with Idempotency
    ikey = str(uuid.uuid4())
    res1 = client.post(f"/api/v1/investigations/{inv_id}/queries", headers=headers, json={"query": "test", "idempotency_key": ikey})
    assert res1.status_code == 200
    exec_id_1 = res1.json()["id"]
    
    res2 = client.post(f"/api/v1/investigations/{inv_id}/queries", headers=headers, json={"query": "test", "idempotency_key": ikey})
    assert res2.status_code == 200
    exec_id_2 = res2.json()["id"]
    
    assert exec_id_1 == exec_id_2 # idempotent!

def test_execution_retry(auth_headers, db_session):
    headers, user = auth_headers
    inv = Investigation(user_id=user.id, title="Test")
    db_session.add(inv)
    db_session.commit()
    
    ex = Execution(investigation_id=inv.id, user_id=user.id, query="hello", status="FAILED")
    db_session.add(ex)
    db_session.commit()
    
    res = client.post(f"/api/v1/executions/{ex.id}/retry", headers=headers)
    assert res.status_code == 200
    new_ex = res.json()["id"]
    assert new_ex != str(ex.id) # new execution ID

def test_unauthorized_access(auth_headers, db_session):
    headers1, user1 = auth_headers
    
    # Create User 2
    u2 = User(email=f"{uuid.uuid4()}@test.com", name="Test2", hashed_password="X")
    db_session.add(u2)
    db_session.commit()
    token2 = create_access_token({"sub": str(u2.id)})
    headers2 = {"Authorization": f"Bearer {token2}"}
    
    inv = Investigation(user_id=user1.id, title="Test")
    db_session.add(inv)
    db_session.commit()
    
    # User 2 tries to access User 1's investigation
    res = client.get(f"/api/v1/investigations/{inv.id}", headers=headers2)
    assert res.status_code == 404

def test_error_contract(auth_headers):
    headers, _ = auth_headers
    res = client.get("/api/v1/investigations/not-a-uuid", headers=headers)
    assert res.status_code == 422
    data = res.json()
    assert "error" in data
    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert "request_id" in data["error"]
