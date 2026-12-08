import pytest
import uuid
import os
from pathlib import Path
from fastapi.testclient import TestClient
from main import app
from database.connection import SessionLocal
from database.models import User, Investigation, UploadedFile, InvestigationSource, Execution, Evidence, Finding, Report, FileType
from auth.auth_handler import create_access_token
from vector_store.chroma_adapter import ChromaAdapter

client = TestClient(app)

@pytest.fixture(scope="module")
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture(scope="module")
def user_victim(db_session):
    u = User(id=uuid.uuid4(), email=f"victim_{uuid.uuid4()}@test.com", name="Victim User", hashed_password="hashed_victim_pw")
    db_session.add(u)
    db_session.commit()
    token = create_access_token({"sub": str(u.id)})
    return {"Authorization": f"Bearer {token}"}, u

@pytest.fixture(scope="module")
def user_attacker(db_session):
    u = User(id=uuid.uuid4(), email=f"attacker_{uuid.uuid4()}@test.com", name="Attacker User", hashed_password="hashed_attacker_pw")
    db_session.add(u)
    db_session.commit()
    token = create_access_token({"sub": str(u.id)})
    return {"Authorization": f"Bearer {token}"}, u

def test_authorization_all_resources(user_victim, user_attacker, db_session):
    headers_victim, victim = user_victim
    headers_attacker, attacker = user_attacker

    # ---------------------------------------------------------
    # 1. SETUP VICTIM RESOURCES
    # ---------------------------------------------------------
    # Uploaded file
    file_id = uuid.uuid4()
    victim_file = UploadedFile(
        id=file_id,
        user_id=victim.id,
        original_name="confidential_finances.csv",
        stored_name=f"{file_id}.csv",
        file_path=f"dummy/path/{file_id}.csv",
        file_type=FileType.CSV,
        file_size=1024,
        is_processed=True,
        cache_status="ready"
    )
    db_session.add(victim_file)

    # Investigation
    inv_id = uuid.uuid4()
    victim_inv = Investigation(
        id=inv_id,
        user_id=victim.id,
        title="Q3 Confidential Audit"
    )
    db_session.add(victim_inv)

    # Execution
    exec_id = uuid.uuid4()
    victim_exec = Execution(
        id=exec_id,
        investigation_id=inv_id,
        user_id=victim.id,
        query="What is the undisclosed burn rate?",
        status="COMPLETED"
    )
    db_session.add(victim_exec)

    # Evidence
    ev_id = uuid.uuid4()
    victim_ev = Evidence(
        id=ev_id,
        investigation_id=inv_id,
        source_id=file_id,
        evidence_type="SQL_RESULT",
        content_excerpt="Burn rate is $1.2M monthly."
    )
    db_session.add(victim_ev)

    # Finding
    find_id = uuid.uuid4()
    victim_finding = Finding(
        id=find_id,
        investigation_id=inv_id,
        title="Critical Burn Rate Finding",
        body="Monthly burn rate exceeds budget by 40%."
    )
    db_session.add(victim_finding)

    # Report
    rep_id = uuid.uuid4()
    victim_report = Report(
        id=rep_id,
        investigation_id=inv_id,
        user_id=victim.id,
        title="Q3 Audit Report",
        report_type="pdf",
        status="COMPLETED",
        file_path="dummy/path/report.pdf",
        file_size=50000
    )
    db_session.add(victim_report)
    db_session.commit()

    # ---------------------------------------------------------
    # 2. TEST RESOURCE 1: UPLOADED FILES
    # ---------------------------------------------------------
    # Read victim file
    res = client.get(f"/api/files/{file_id}", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not read victim file"

    # Status check victim file
    res = client.get(f"/api/files/{file_id}/status", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not check victim file status"

    # Delete victim file
    res = client.delete(f"/api/files/{file_id}", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not delete victim file"

    # ---------------------------------------------------------
    # 3. TEST RESOURCE 2: INVESTIGATIONS
    # ---------------------------------------------------------
    # Read victim investigation
    res = client.get(f"/api/v1/investigations/{inv_id}", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not read victim investigation"

    # Delete victim investigation
    res = client.delete(f"/api/v1/investigations/{inv_id}", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not delete victim investigation"

    # Add source to victim investigation
    res = client.post(f"/api/v1/investigations/{inv_id}/sources", headers=headers_attacker, json={"source_id": str(file_id)})
    assert res.status_code in (403, 404), "Attacker should not add source to victim investigation"

    # List sources of victim investigation
    res = client.get(f"/api/v1/investigations/{inv_id}/sources", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not list victim investigation sources"

    # ---------------------------------------------------------
    # 4. TEST RESOURCE 3: EXECUTIONS
    # ---------------------------------------------------------
    # Read victim execution
    res = client.get(f"/api/v1/executions/{exec_id}", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not read victim execution"

    # List victim executions
    res = client.get(f"/api/v1/investigations/{inv_id}/executions", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not list victim executions"

    # Retry victim execution
    res = client.post(f"/api/v1/executions/{exec_id}/retry", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not retry victim execution"

    # Execute query on victim investigation
    res = client.post(f"/api/v1/investigations/{inv_id}/queries", headers=headers_attacker, json={"query": "Steal data"})
    assert res.status_code in (403, 404), "Attacker should not launch query on victim investigation"

    # ---------------------------------------------------------
    # 5. TEST RESOURCE 4: EVIDENCE
    # ---------------------------------------------------------
    # List evidence of victim investigation
    res = client.get(f"/api/v1/investigations/{inv_id}/evidence", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not list victim evidence"

    # ---------------------------------------------------------
    # 6. TEST RESOURCE 5: FINDINGS
    # ---------------------------------------------------------
    # List findings of victim investigation
    res = client.get(f"/api/v1/investigations/{inv_id}/findings", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not list victim findings"

    # Read specific victim finding
    res = client.get(f"/api/v1/investigations/findings/{find_id}", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not read victim finding"

    # ---------------------------------------------------------
    # 7. TEST RESOURCE 6: ANALYTICAL ENDPOINTS
    # ---------------------------------------------------------
    # Forecast with victim file
    res = client.post("/api/forecast/run", headers=headers_attacker, json={
        "file_id": str(file_id),
        "date_column": "date",
        "target_column": "amount"
    })
    assert res.status_code in (400, 403, 404), "Attacker should not run forecast on victim file"

    # Anomaly with victim file
    res = client.post("/api/anomaly/run", headers=headers_attacker, json={
        "file_id": str(file_id)
    })
    assert res.status_code in (400, 403, 404), "Attacker should not run anomaly detection on victim file"

    # ---------------------------------------------------------
    # 8. TEST RESOURCE 7: REPORT GENERATION
    # ---------------------------------------------------------
    # Generate report on victim investigation
    res = client.post(f"/api/v1/investigations/{inv_id}/reports", headers=headers_attacker, json={
        "format": "pdf",
        "title": "Stolen Report"
    })
    assert res.status_code in (403, 404), "Attacker should not trigger report generation on victim investigation"

    # ---------------------------------------------------------
    # 9. TEST RESOURCE 8: REPORT DOWNLOADS
    # ---------------------------------------------------------
    # Read victim report record
    res = client.get(f"/api/v1/reports/{rep_id}", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not view victim report record"

    # Download victim report file
    res = client.get(f"/api/v1/reports/{rep_id}/download", headers=headers_attacker)
    assert res.status_code in (403, 404), "Attacker should not download victim report"

    # ---------------------------------------------------------
    # 10. TEST RESOURCE 9: VECTOR RETRIEVAL ISOLATION
    # ---------------------------------------------------------
    adapter = ChromaAdapter(persist_directory="./tests/fixtures/chroma_db_auth_test")
    col_victim = f"user_{str(victim.id).replace('-','')[:20]}"
    col_attacker = f"user_{str(attacker.id).replace('-','')[:20]}"

    try:
        adapter.client.delete_collection(col_victim)
        adapter.client.delete_collection(col_attacker)
    except Exception:
        pass

    # Index victim secret
    adapter.index_chunks(
        collection_name=col_victim,
        chunks=[{"text": "Victim Top Secret Strategy 2026"}],
        embeddings=[[0.3, 0.7]],
        metadatas=[{"file_id": str(file_id)}],
        ids=["chunk_v1"]
    )

    # Attacker searches their own collection
    adapter.index_chunks(
        collection_name=col_attacker,
        chunks=[{"text": "Attacker public notes"}],
        embeddings=[[0.3, 0.7]],
        metadatas=[{"file_id": "att_f1"}],
        ids=["chunk_a1"]
    )

    attacker_res = adapter.search(col_attacker, [0.3, 0.7], top_k=5)
    # Attacker search never returns victim secret
    docs = [d for sublist in attacker_res["documents"] for d in sublist]
    assert "Victim Top Secret Strategy 2026" not in docs
    assert "Attacker public notes" in docs

    # Clean up test collections
    try:
        adapter.client.delete_collection(col_victim)
        adapter.client.delete_collection(col_attacker)
    except Exception:
        pass
