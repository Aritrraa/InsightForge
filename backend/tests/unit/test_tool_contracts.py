import pytest
import uuid
import asyncio
from unittest.mock import patch, MagicMock
from tools.registry import ToolRegistry, register_default_tools, registry
from tools.base import ToolRequest
from tools.sql_tool import StructuredSQLTool
from tools.forecast_tool import ForecastTool
from tools.anomaly_tool import AnomalyTool
from tools.sentiment_tool import SentimentTool
from tools.retrieval_tool import DocumentRetrievalTool

def test_tool_registry():
    # Test registry initialization and retrieval
    t = registry.get_tool("structured_sql")
    assert isinstance(t, StructuredSQLTool)
    
    t_fc = registry.get_tool("forecast")
    assert isinstance(t_fc, ForecastTool)
    
    t_an = registry.get_tool("anomaly_detection")
    assert isinstance(t_an, AnomalyTool)
    
    t_st = registry.get_tool("sentiment_analysis")
    assert isinstance(t_st, SentimentTool)
    
    t_rt = registry.get_tool("document_retrieval")
    assert isinstance(t_rt, DocumentRetrievalTool)
    
    docs = registry.discover_tools()
    assert len(docs) >= 5
    ids = [d["tool_id"] for d in docs]
    assert "structured_sql" in ids
    assert "forecast" in ids
    assert "anomaly_detection" in ids
    assert "sentiment_analysis" in ids
    assert "document_retrieval" in ids

@pytest.mark.asyncio
async def test_sql_destructive_query_rejection():
    tool = StructuredSQLTool()
    req = ToolRequest(
        investigation_id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        source_refs=[], # no source triggers fast fail
        query="DROP TABLE users;"
    )
    result = await tool.execute(req)
    assert result.status == "failed"
    assert "No source provided" in result.safe_error_information

@pytest.mark.asyncio
@patch('tools.sentiment_tool.decrypt_key')
@patch('tools.sentiment_tool._run_groq_sentiment_async')
@patch('tools.sentiment_tool.load_df')
@patch('tools.sentiment_tool.SessionLocal')
async def test_sentiment_tool_mocked(mock_db, mock_load_df, mock_groq, mock_decrypt):
    mock_decrypt.return_value = "fake_key"
    # Mock dependencies
    import pandas as pd
    mock_load_df.return_value = pd.DataFrame({"text_col": ["good", "bad"]})
    mock_groq.return_value = [{"label": "POSITIVE", "score": 0.9}, {"label": "NEGATIVE", "score": 0.8}]
    
    # Mock DB session
    session_instance = MagicMock()
    mock_db.return_value.__enter__.return_value = session_instance
    key_record = MagicMock()
    key_record.encrypted_key = b"fake"
    file_record = MagicMock()
    file_record.file_type = "csv"
    # 1st query: APIKey, 2nd: UploadedFile
    session_instance.query.return_value.filter.return_value.first.side_effect = [key_record, file_record, MagicMock()]
    
    req = ToolRequest(
        investigation_id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        source_refs=[uuid.uuid4()],
        query="sentiment",
        normalized_parameters={"text_column": "text_col"}
    )
    
    tool = SentimentTool()
    result = await tool.execute(req)
    assert result.status == "completed"
    assert result.structured_output["executions"][0]["total_reviews"] == 2
    assert result.structured_output["executions"][0]["positive_count"] == 1
    assert result.structured_output["executions"][0]["negative_count"] == 1
    assert len(result.evidence_candidates) == 1
    assert result.evidence_candidates[0]["evidence_type"] == "sentiment_result"

@pytest.mark.asyncio
@patch('tools.retrieval_tool.get_vector_repository')
@patch('tools.retrieval_tool.SessionLocal')
@patch('rag.gemini_embeddings.GeminiEmbeddings.embed_query')
async def test_document_retrieval_tool_mocked(mock_embed, mock_db, mock_get_repo):
    # Mock DB session
    session_instance = MagicMock()
    mock_db.return_value.__enter__.return_value = session_instance
    key_record = MagicMock()
    key_record.encrypted_key = b"gAAAAAB..."
    session_instance.query.return_value.filter.return_value.first.return_value = key_record
    
    mock_repo = MagicMock()
    mock_repo.search.return_value = {
        "documents": [["Test semantic chunk"]],
        "metadatas": [[{"file_id": "fake_id"}]],
        "distances": [[0.123]]
    }
    mock_get_repo.return_value = mock_repo
    
    with patch('tools.retrieval_tool.decrypt_key', return_value="fake_key"):
        mock_embed.return_value = [0.1, 0.2, 0.3]
        
        req = ToolRequest(
            investigation_id=uuid.uuid4(),
            user_id=uuid.uuid4(),
            source_refs=[uuid.uuid4()],
            query="find test data"
        )
        
        tool = DocumentRetrievalTool()
        result = await tool.execute(req)
        
        assert result.status == "completed"
        assert len(result.structured_output["chunks"]) == 1
        assert result.structured_output["chunks"][0]["content"] == "Test semantic chunk"
        assert len(result.evidence_candidates) == 1
        assert result.evidence_candidates[0]["evidence_type"] == "document_chunk"
