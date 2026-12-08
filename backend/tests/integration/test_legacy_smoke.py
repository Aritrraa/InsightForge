import pytest
from fastapi.testclient import TestClient
from main import app
from database.connection import SessionLocal
from database.models import User
import uuid

# Provide a test client
client = TestClient(app)

@pytest.fixture
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()

def test_legacy_auth_smoke(db_session):
    # Verify we haven't broken the main auth endpoints
    # 1. Login with bad credentials should fail gracefully (401/404/etc), not 500
    res = client.post("/api/auth/login", data={"username": "nonexistent@test.com", "password": "bad"})
    assert res.status_code in [401, 404, 403, 400]
    
def test_sqlite_analytical_cache_lifecycle():
    # The cache rebuilding path is inside services/rag_service.py: rebuild_sqlite_table_bg
    # We test that the isolated SQLite logic is intact.
    from services.rag_service import _do_sqlite_rebuild_sync
    import pandas as pd
    import os
    from pathlib import Path
    
    # 1. Create a dummy CSV
    df = pd.DataFrame({"colA": [1, 2], "colB": [3, 4]})
    file_path = "tests/fixtures/dummy.csv"
    os.makedirs("tests/fixtures", exist_ok=True)
    df.to_csv(file_path, index=False)
    
    file_uuid = uuid.uuid4()
    user_id = str(uuid.uuid4())
    
    upload_dir = Path(os.getenv("UPLOAD_DIR", "./uploaded_files"))
    sqlite_db_path = upload_dir / user_id / "cache.db"
    
    # Ensure dir exists for the test
    os.makedirs(sqlite_db_path.parent, exist_ok=True)
    
    # 2. Rebuild
    table_name = _do_sqlite_rebuild_sync(file_uuid, file_path, "csv", user_id)
    
    # 3. Cache exists
    assert sqlite_db_path.exists()
    
    # 4. Verify data
    import sqlite3
    conn = sqlite3.connect(str(sqlite_db_path))
    cursor = conn.cursor()
    cursor.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()
    assert len(rows) == 2
    assert rows[0][0] == 1
    
    # Cleanup
    conn.close()
    if sqlite_db_path.exists():
        os.remove(sqlite_db_path)
    if os.path.exists(file_path):
        os.remove(file_path)
