import pytest
import uuid
import openpyxl
import io
from fastapi.testclient import TestClient
from main import app
from database.connection import SessionLocal
from database.models import User, Investigation
from auth.auth_handler import create_access_token
from services.rag_service import RagService
from reporting.schemas import ReportDocument, AssemblerEvidence, AssemblerExecution, AssemblerFinding
from reporting.csv_renderer import CSVRenderer, _sanitize_cell as csv_sanitize
from reporting.excel_renderer import ExcelRenderer, _sanitize_cell as excel_sanitize
from datetime import datetime

client = TestClient(app)

@pytest.fixture(scope="module")
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture(scope="module")
def user_a(db_session):
    u = User(email=f"user_a_{uuid.uuid4()}@test.com", name="User A", hashed_password="hashed_dummy_password")
    db_session.add(u)
    db_session.commit()
    token = create_access_token({"sub": str(u.id)})
    return {"Authorization": f"Bearer {token}"}, u

@pytest.fixture(scope="module")
def user_b(db_session):
    u = User(email=f"user_b_{uuid.uuid4()}@test.com", name="User B", hashed_password="hashed_dummy_password")
    db_session.add(u)
    db_session.commit()
    token = create_access_token({"sub": str(u.id)})
    return {"Authorization": f"Bearer {token}"}, u

# ==============================================================================
# 1. OWASP Security Headers
# ==============================================================================
def test_owasp_security_headers_present():
    """Verify that all HTTP responses include critical OWASP defensive headers."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert response.headers.get("X-XSS-Protection") == "1; mode=block"
    assert response.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"

# ==============================================================================
# 2. Password Policy Validation
# ==============================================================================
def test_password_policy_rejection():
    """Verify that weak passwords (< 8 characters or blank) are rejected with 422."""
    # Under 8 chars
    res_short = client.post("/api/auth/register", json={
        "email": f"test_{uuid.uuid4()}@example.com",
        "password": "short",
        "name": "Short Password User"
    })
    assert res_short.status_code == 422
    assert "at least 8 characters" in str(res_short.json()) or "String should have at least 8 characters" in str(res_short.json())

    # Whitespace only
    res_blank = client.post("/api/auth/register", json={
        "email": f"test_{uuid.uuid4()}@example.com",
        "password": "        ",
        "name": "Blank Password User"
    })
    assert res_blank.status_code == 422
    assert "Password must contain at least 8 non-whitespace characters" in str(res_blank.json())

# ==============================================================================
# 3. SQL Injection & Multi-Statement Protection
# ==============================================================================
def test_sql_injection_defense():
    """Verify that RagService rejects malicious SQL, stacked queries, and non-SELECTs."""
    # Stacked statement
    err1 = RagService.validate_sql("SELECT * FROM sales; DROP TABLE users;")
    assert "Multi-statement SQL queries are forbidden" in err1

    # Destructive DROP statement
    err2 = RagService.validate_sql("DROP TABLE users;")
    assert "Security Error" in err2

    # Forbidden keyword within SELECT
    err3 = RagService.validate_sql("SELECT * FROM sales WHERE id = 1 UNION SELECT pragma FROM config")
    assert "Destructive or unauthorized SQL statement rejected" in err3

    # Destructive keyword inside query
    err4 = RagService.validate_sql("SELECT * FROM sales; INSERT INTO users VALUES (1, 'bad')")
    assert "Multi-statement SQL queries are forbidden" in err4

    # Non-SELECT/WITH write statement
    err5 = RagService.validate_sql("UPDATE sales SET amount = 0")
    assert "Only read-only SELECT or WITH statements are allowed" in err5

    # sqlite_master enumeration attempt
    err6 = RagService.validate_sql("SELECT name FROM sqlite_master WHERE type='table'")
    assert "Destructive or unauthorized SQL statement rejected" in err6

    # Table allowlist enforcement
    err7 = RagService.validate_sql("SELECT id FROM other_table", allowed_table="file_123_abc")
    assert "Query must target the authorized table `file_123_abc`" in err7

    # Authorized table pass
    assert RagService.validate_sql("SELECT id, amount FROM file_123_abc WHERE amount > 100", allowed_table="file_123_abc") is None

    # Legitimate SELECT without table constraint should pass
    assert RagService.validate_sql("SELECT id, amount FROM sales WHERE amount > 100") is None

# ==============================================================================
# 4. CSV & Excel Formula Injection (CWE-1236)
# ==============================================================================
def test_formula_injection_sanitization():
    """Verify that potentially executable formulas in CSV/Excel exports are neutralized."""
    # Test sanitization helper directly
    assert csv_sanitize("=1+1") == "'=1+1"
    assert csv_sanitize("+cmd|' /C calc'!A0") == "'+cmd|' /C calc'!A0"
    assert csv_sanitize("-SUM(A1:A10)") == "'-SUM(A1:A10)"
    assert csv_sanitize("@SUM(A1:A10)") == "'@SUM(A1:A10)"
    assert csv_sanitize("\tTAB") == "'\tTAB"
    assert csv_sanitize("Normal text") == "Normal text"
    assert csv_sanitize(12345) == "12345"

    # Test CSVRenderer output
    doc = ReportDocument(
        investigation_id=uuid.uuid4(),
        title="Formula Test",
        created_at=datetime.utcnow(),
        all_evidence=[
            AssemblerEvidence(
                id=uuid.uuid4(),
                evidence_type="SQL_RESULT",
                source_name="malicious.csv",
                location_json=[
                    {"col_a": "=cmd|' /C calc'!A0", "col_b": "+12345", "col_c": "Safe"}
                ]
            )
        ]
    )
    csv_bytes = CSVRenderer.render(doc)
    csv_text = csv_bytes.decode("utf-8")
    assert "'=cmd|' /C calc'!A0" in csv_text
    assert "'+12345" in csv_text
    assert "Safe" in csv_text

    # Test ExcelRenderer output
    excel_bytes = ExcelRenderer.render(doc)
    wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))
    ws_sql = wb["SQL_1"]
    row_vals = [cell.value for cell in ws_sql[2]]
    assert "'=cmd|' /C calc'!A0" in row_vals
    assert "'+12345" in row_vals
    assert "Safe" in row_vals

# ==============================================================================
# 5. IDOR & Tenant Isolation
# ==============================================================================
def test_idor_tenant_isolation(user_a, user_b, db_session):
    """Verify that User B cannot access, read, or delete User A's investigations."""
    headers_a, u_a = user_a
    headers_b, u_b = user_b

    # User A creates an investigation
    res_create = client.post("/api/v1/investigations", headers=headers_a, json={"title": "User A Private Investigation"})
    assert res_create.status_code == 201
    inv_id = res_create.json()["id"]

    # User B tries to read User A's investigation -> should return 404
    res_b_read = client.get(f"/api/v1/investigations/{inv_id}", headers=headers_b)
    assert res_b_read.status_code == 404
    b_data = res_b_read.json()
    msg = b_data.get("error", {}).get("message") or b_data.get("detail")
    assert msg == "Investigation not found"

    # User B tries to execute a query on User A's investigation -> should return 404
    res_b_query = client.post(f"/api/v1/investigations/{inv_id}/queries", headers=headers_b, json={
        "query": "Give me confidential data"
    })
    assert res_b_query.status_code == 404

    # User B tries to delete User A's investigation -> should return 404
    res_b_del = client.delete(f"/api/v1/investigations/{inv_id}", headers=headers_b)
    assert res_b_del.status_code == 404

    # User A successfully reads their own investigation
    res_a_read = client.get(f"/api/v1/investigations/{inv_id}", headers=headers_a)
    assert res_a_read.status_code == 200
    assert res_a_read.json()["title"] == "User A Private Investigation"


# ==============================================================================
# 6. SQLite Query Interruption & Resource Safety (Task 3)
# ==============================================================================
@pytest.mark.asyncio
async def test_sqlite_query_interruption_and_recovery(tmp_path):
    """Verify that runaway queries are stopped by SQLite C-level interrupt,
    connections are cleaned up, and subsequent queries execute successfully.
    """
    import aiosqlite
    import sqlite3
    import asyncio
    import time

    db_path = tmp_path / "test_safety.db"
    async with aiosqlite.connect(str(db_path)) as conn:
        await conn.execute("CREATE TABLE records (id INTEGER PRIMARY KEY, val TEXT);")
        await conn.execute("INSERT INTO records VALUES (1, 'active');")
        await conn.commit()

    db_uri = f"file:{db_path.absolute()}?mode=ro"
    async with aiosqlite.connect(db_uri, uri=True) as conn:
        loop = asyncio.get_running_loop()
        # Schedule interrupt at 0.25 seconds
        timer = loop.call_later(0.25, conn._conn.interrupt)
        start_time = time.monotonic()
        aborted = False

        try:
            # Intentionally runaway recursive query
            expensive_sql = "WITH RECURSIVE r(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM r) SELECT count(*) FROM r;"
            async with conn.execute(expensive_sql) as cursor:
                await cursor.fetchall()
        except (aiosqlite.OperationalError, sqlite3.OperationalError) as exc:
            aborted = True
            assert "interrupted" in str(exc).lower()
        finally:
            timer.cancel()

        duration = time.monotonic() - start_time
        assert aborted, "Runaway SQLite query was not interrupted!"
        assert duration < 2.0, f"Query took too long to terminate: {duration:.2f}s"

        # Verify connection remains healthy and subsequent queries work cleanly
        async with conn.execute("SELECT val FROM records WHERE id = 1;") as cursor:
            row = await cursor.fetchone()
            assert row is not None
            assert row[0] == "active"

