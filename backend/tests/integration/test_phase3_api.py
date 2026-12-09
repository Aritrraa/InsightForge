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

    list_res = client.get(f"/api/v1/investigations/{inv_id}/executions", headers=headers)
    assert list_res.status_code == 200
    assert any(item["id"] == exec_id_1 for item in list_res.json())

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

def test_findings_and_evidence_serialization(auth_headers, db_session):
    from database.models import Finding, Evidence, FindingEvidence, UploadedFile, Step, ToolRun
    from orchestration.evidence_builder import EvidenceBuilder
    from tools.base import ToolResult

    headers, user = auth_headers
    inv = Investigation(user_id=user.id, title="Findings Serialization Test")
    other_inv = Investigation(user_id=user.id, title="Other Investigation")
    src = UploadedFile(
        id=uuid.uuid4(),
        user_id=user.id,
        original_name="regional_sales.csv",
        stored_name="regional_sales.csv",
        file_path="x",
        file_type="csv",
    )
    db_session.add_all([inv, other_inv, src])
    db_session.commit()

    step = Step(investigation_id=inv.id, sequence_order=1, step_type="tool_execution", status="completed")
    db_session.add(step)
    db_session.commit()

    tr = ToolRun(step_id=step.id, investigation_id=inv.id, tool_id="structured_sql", status="completed")
    db_session.add(tr)
    db_session.commit()

    builder = EvidenceBuilder(db_session)
    built_ids = builder.build_from_tool_result(
        str(inv.id),
        str(tr.id),
        ToolResult(
            status="completed",
            evidence_candidates=[
                {
                    "evidence_type": "sql_result",
                    "source_id": str(src.id),
                    "location_json": {"query": "SELECT region, SUM(revenue) FROM sales GROUP BY region"},
                    "metadata_json": {"row_count": 4},
                    "content_excerpt": "North: 125000",
                }
            ],
        ),
    )
    assert len(built_ids) == 1
    ev_id = uuid.UUID(built_ids[0])

    # Evidence attached to a different investigation must not leak into inv's endpoint
    other_ev = Evidence(
        investigation_id=other_inv.id,
        evidence_type="sql_result",
        content_excerpt="Other investigation data",
    )
    finding = Finding(
        investigation_id=inv.id,
        title="Regional Revenue Breakdown",
        body=(
            "**Summary**: North region leads overall revenue.\n\n"
            "**Key Findings**:\n"
            "- North generated 125000 in Q3.\n"
            "- South trailed at 82000.\n\n"
            "**Limitations**: Excludes pending invoices."
        ),
        status="draft",
    )
    db_session.add_all([other_ev, finding])
    db_session.commit()

    link = FindingEvidence(finding_id=finding.id, evidence_id=ev_id)
    db_session.add(link)
    db_session.commit()

    ev_res = client.get(f"/api/v1/investigations/{inv.id}/evidence", headers=headers)
    assert ev_res.status_code == 200
    ev_json = ev_res.json()
    assert len(ev_json) == 1
    assert ev_json[0]["id"] == str(ev_id)
    assert ev_json[0]["investigation_id"] == str(inv.id)
    assert ev_json[0]["source_name"] == "regional_sales.csv"
    assert ev_json[0]["tool_used"] == "structured_sql"
    assert ev_json[0]["location_json"] == {"query": "SELECT region, SUM(revenue) FROM sales GROUP BY region"}

    f_res = client.get(f"/api/v1/investigations/{inv.id}/findings", headers=headers)
    assert f_res.status_code == 200
    findings_json = f_res.json()
    assert len(findings_json) == 1
    assert findings_json[0]["id"] == str(finding.id)
    assert findings_json[0]["investigation_id"] == str(inv.id)
    assert findings_json[0]["summary"] == "North region leads overall revenue."
    assert findings_json[0]["key_points"] == ["North generated 125000 in Q3.", "South trailed at 82000."]
    assert findings_json[0]["limitations"] == "Excludes pending invoices."
    assert findings_json[0]["evidence_ids"] == [str(ev_id)]

    one_res = client.get(f"/api/v1/investigations/findings/{finding.id}", headers=headers)
    assert one_res.status_code == 200
    assert one_res.json()["summary"] == "North region leads overall revenue."
    assert one_res.json()["evidence_ids"] == [str(ev_id)]

    # Empty state check on new investigation with zero findings/evidence
    empty_inv = Investigation(user_id=user.id, title="Empty Inv")
    db_session.add(empty_inv)
    db_session.commit()
    assert client.get(f"/api/v1/investigations/{empty_inv.id}/evidence", headers=headers).json() == []
    assert client.get(f"/api/v1/investigations/{empty_inv.id}/findings", headers=headers).json() == []
