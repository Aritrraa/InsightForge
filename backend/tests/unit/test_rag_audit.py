"""Phase 6 audit tests for RAG ingestion, retrieval, isolation, and error paths."""

import uuid
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient

from main import app
from database.connection import get_db
from database.models import UploadedFile, User
from auth.auth_handler import get_current_user
from rag.gemini_embeddings import GeminiEmbeddingError
from services.rag_service import RagService
from tools.base import ToolRequest
from tools.retrieval_tool import DocumentRetrievalTool


@pytest.mark.asyncio
async def test_document_retrieval_tool_missing_gemini_key(monkeypatch):
    monkeypatch.delenv("DEFAULT_GEMINI_API_KEY", raising=False)
    with patch("tools.retrieval_tool.SessionLocal") as mock_db:
        session_inst = MagicMock()
        mock_db.return_value.__enter__.return_value = session_inst
        session_inst.query.return_value.filter.return_value.first.return_value = None

        tool = DocumentRetrievalTool()
        result = await tool.execute(
            ToolRequest(
                investigation_id=uuid.uuid4(),
                user_id=uuid.uuid4(),
                source_refs=[uuid.uuid4()],
                query="Summarize market risks",
            )
        )

    assert result.status == "failed"
    assert "Missing Gemini API key" in result.safe_error_information


@pytest.mark.asyncio
async def test_document_retrieval_tool_empty_results():
    with patch("tools.retrieval_tool.SessionLocal") as mock_db, \
         patch("tools.retrieval_tool.decrypt_key", return_value="fake-gemini-key"), \
         patch("rag.gemini_embeddings.GeminiEmbeddings.embed_query", return_value=[0.1, 0.2, 0.3]), \
         patch("tools.retrieval_tool.get_vector_repository") as mock_get_repo:
        session_inst = MagicMock()
        mock_db.return_value.__enter__.return_value = session_inst
        session_inst.query.return_value.filter.return_value.first.return_value = MagicMock(encrypted_key=b"enc")

        mock_repo = MagicMock()
        mock_repo.search.return_value = {"documents": [[]], "metadatas": [[]], "distances": [[]]}
        mock_get_repo.return_value = mock_repo

        tool = DocumentRetrievalTool()
        result = await tool.execute(
            ToolRequest(
                investigation_id=uuid.uuid4(),
                user_id=uuid.uuid4(),
                source_refs=[uuid.uuid4()],
                query="Unmatched phrase",
            )
        )

    assert result.status == "completed"
    assert result.structured_output == {"chunks": []}
    assert result.evidence_candidates == []


@pytest.mark.asyncio
async def test_document_retrieval_tool_handles_embedding_failure():
    with patch("tools.retrieval_tool.SessionLocal") as mock_db, \
         patch("tools.retrieval_tool.decrypt_key", return_value="fake-gemini-key"), \
         patch("rag.gemini_embeddings.GeminiEmbeddings.embed_query", side_effect=GeminiEmbeddingError("HTTP 503")):
        session_inst = MagicMock()
        mock_db.return_value.__enter__.return_value = session_inst
        session_inst.query.return_value.filter.return_value.first.return_value = MagicMock(encrypted_key=b"enc")

        tool = DocumentRetrievalTool()
        result = await tool.execute(
            ToolRequest(
                investigation_id=uuid.uuid4(),
                user_id=uuid.uuid4(),
                source_refs=[uuid.uuid4()],
                query="Summarize Q3 risks",
            )
        )

    assert result.status == "failed"
    assert "Retrieval failed" in result.safe_error_information


@pytest.mark.asyncio
async def test_rag_service_extract_chunks_handles_malformed_pdf(tmp_path):
    from fastapi import HTTPException

    bad_pdf = tmp_path / "corrupt.pdf"
    bad_pdf.write_bytes(b"not-a-valid-pdf-stream")

    file_rec = UploadedFile(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        original_name="corrupt.pdf",
        stored_name="corrupt.pdf",
        file_path=str(bad_pdf),
        file_type="pdf",
    )
    service = RagService(db=None)
    with pytest.raises(HTTPException) as exc_info:
        await service.extract_chunks(file_rec)
    assert exc_info.value.status_code == 400
    assert "malformed" in exc_info.value.detail.lower()
    assert str(tmp_path) not in exc_info.value.detail


def test_rag_ingest_rejects_missing_key_and_cross_user_file(tmp_path, monkeypatch):
    monkeypatch.delenv("DEFAULT_GEMINI_API_KEY", raising=False)
    sample_pdf = tmp_path / "sample.pdf"
    sample_pdf.write_text("dummy", encoding="utf-8")

    user_a = User(id=uuid.uuid4(), email="usera@test.com", name="User A", is_active=True)
    file_id = uuid.uuid4()
    owned_file = UploadedFile(
        id=file_id,
        user_id=user_a.id,
        original_name="sample.pdf",
        stored_name="sample.pdf",
        file_path=str(sample_pdf),
        file_type="pdf",
    )

    mock_db = MagicMock()
    # First call (owned file), APIKey query returns None
    mock_db.query.return_value.filter.return_value.first.side_effect = [owned_file, None]

    app.dependency_overrides[get_db] = lambda: mock_db
    app.dependency_overrides[get_current_user] = lambda: user_a
    client = TestClient(app)

    try:
        with patch.object(RagService, "extract_chunks", return_value=[{"text": "Hello market", "idx": 0}]):
            res = client.post("/api/rag/ingest", json={"file_id": str(file_id)})
        assert res.status_code == 400
        assert "Gemini API key" in res.json()["error"]["message"]

        # Cross-user access check returns 404 when DB filter excludes foreign file
        mock_db.query.return_value.filter.return_value.first.side_effect = [None]
        res_foreign = client.post("/api/rag/ingest", json={"file_id": str(uuid.uuid4())})
        assert res_foreign.status_code == 404
    finally:
        app.dependency_overrides = {}
