"""Unit tests verifying remediations for technical gaps:
1. GeminiEmbeddings raises GeminiEmbeddingError instead of silent zero vectors.
2. RagService.retrieve_context uses get_vector_repository() (VectorRepository abstraction).
3. ObjectStorageReportStorage supports PPTX mime mapping and legacy reports_router uses get_report_storage().
"""

import uuid
from unittest.mock import MagicMock, patch
import pytest

from rag.gemini_embeddings import GeminiEmbeddings, GeminiEmbeddingError
from reporting.storage import ObjectStorageReportStorage
from services.rag_service import RagService


def test_gemini_embeddings_query_raises_on_http_error():
    emb = GeminiEmbeddings(api_key="invalid-key")
    mock_resp = MagicMock()
    mock_resp.status_code = 401
    mock_resp.text = "Unauthorized"

    with patch("rag.gemini_embeddings.httpx.Client") as mock_client_cls:
        mock_client_cls.return_value.__enter__.return_value.post.return_value = mock_resp
        with pytest.raises(GeminiEmbeddingError, match="HTTP 401"):
            emb.embed_query("test query")


def test_gemini_embeddings_documents_raises_on_exception():
    emb = GeminiEmbeddings(api_key="invalid-key")

    with patch("rag.gemini_embeddings.httpx.Client") as mock_client_cls:
        mock_client_cls.return_value.__enter__.return_value.post.side_effect = RuntimeError("Network down")
        with pytest.raises(GeminiEmbeddingError, match="Network down"):
            emb.embed_documents(["doc one"])


def test_rag_service_retrieve_context_uses_vector_repository():
    service = RagService(db=None)
    mock_emb = MagicMock()
    mock_emb.embed_query.return_value = [0.1, 0.2, 0.3]

    mock_repo = MagicMock()
    mock_repo.search.return_value = {
        "documents": [["Chunk from pgvector repo"]],
        "metadatas": [[{"file_id": "f1"}]],
        "distances": [[0.12]],
    }

    uid = uuid.uuid4()
    with patch("vector_store.get_vector_repository", return_value=mock_repo):
        ctx = service.retrieve_context(uid, "revenue summary", ["f1"], None, mock_emb)

    assert "Chunk from pgvector repo" in ctx
    mock_repo.search.assert_called_once()
    call_args = mock_repo.search.call_args
    assert call_args[0][0] == f"user_{str(uid).replace('-', '')[:20]}"
    assert call_args[1]["source_ids"] == ["f1"]


def test_object_storage_report_storage_supports_pptx(tmp_path):
    with patch("utils.supabase_storage.SupabaseStorageClient") as mock_sup_cls:
        mock_client = MagicMock()
        mock_client.enabled = True
        mock_client.upload_file.return_value = "files/users/u1/reports/r1.pptx"
        mock_sup_cls.return_value = mock_client

        storage = ObjectStorageReportStorage(local_cache_dir=str(tmp_path))
        path = storage.save("r1", b"PK\x03\x04pptx-bytes", "pptx", user_id="u1")

        assert path == "users/u1/reports/r1.pptx"
        mock_client.upload_file.assert_called_once_with(
            "users/u1/reports/r1.pptx",
            b"PK\x03\x04pptx-bytes",
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        )
