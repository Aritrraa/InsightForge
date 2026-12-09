"""Unit tests for Phase 4 provider validation & Phase 5 Groq HTTP 429 resilience."""

import json
import uuid
from unittest.mock import AsyncMock, MagicMock, patch
import httpx
import pandas as pd
import pytest

from orchestration.executor import ToolExecutor
from orchestration.state import ExecutionPlan, ExecutionPlanStep, ExecutionState
from providers.llm.factory import get_llm_provider, validate_llm_provider
from providers.llm.gemini import GeminiProvider
from providers.llm.groq import GroqProvider
from providers.llm.groq_resilience import (
    GroqAPIError,
    GroqRateLimitError,
    post_groq_chat_with_retry,
    run_groq_sentiment_batches,
)
from tools.base import ToolRequest, ToolResult
from tools.sentiment_tool import SentimentTool


def test_provider_validation_and_factory_parity():
    assert validate_llm_provider("Groq") == "groq"
    assert validate_llm_provider("GEMINI") == "gemini"
    assert isinstance(get_llm_provider("groq"), GroqProvider)
    assert isinstance(get_llm_provider("gemini"), GeminiProvider)

    with pytest.raises(ValueError, match="planned and not yet implemented"):
        validate_llm_provider("openai")

    with pytest.raises(ValueError, match="Unsupported LLM provider"):
        get_llm_provider("unknown_llm")


@pytest.mark.asyncio
async def test_groq_retry_respects_retry_after_and_succeeds():
    rate_limit_resp = MagicMock()
    rate_limit_resp.status_code = 429
    rate_limit_resp.headers = {"Retry-After": "0.05"}
    rate_limit_resp.json.return_value = {"error": {"message": "Rate limit reached"}}

    ok_resp = MagicMock()
    ok_resp.status_code = 200
    ok_resp.json.return_value = {"choices": [{"message": {"content": '{"results": []}'}}]}

    mock_client = MagicMock()
    mock_client.post = AsyncMock(side_effect=[rate_limit_resp, ok_resp])

    sleep_calls = []

    async def fake_sleep(delay):
        sleep_calls.append(delay)

    with patch("providers.llm.groq_resilience.asyncio.sleep", side_effect=fake_sleep):
        data = await post_groq_chat_with_retry(
            mock_client,
            "gsk_secret_do_not_leak",
            {"model": "test", "messages": []},
            max_retries=3,
            base_backoff=1.0,
            max_backoff=5.0,
        )

    assert "choices" in data
    assert mock_client.post.call_count == 2
    assert sleep_calls == [0.05]


@pytest.mark.asyncio
async def test_groq_retry_exhaustion_raises_without_leaking_key(caplog):
    rate_limit_resp = MagicMock()
    rate_limit_resp.status_code = 429
    rate_limit_resp.headers = {}
    rate_limit_resp.json.return_value = {"error": {"message": "Rate limit reached on OTPM"}}

    mock_client = MagicMock()
    mock_client.post = AsyncMock(return_value=rate_limit_resp)

    secret_key = "gsk_super_secret_token_999"
    with patch("providers.llm.groq_resilience.asyncio.sleep", new=AsyncMock()):
        with pytest.raises(GroqRateLimitError) as exc_info:
            await post_groq_chat_with_retry(
                mock_client,
                secret_key,
                {"model": "test", "messages": []},
                max_retries=3,
                base_backoff=0.01,
                max_backoff=0.05,
            )

    assert mock_client.post.call_count == 3
    assert exc_info.value.status_code == 429
    assert secret_key not in str(exc_info.value)
    assert secret_key not in caplog.text


@pytest.mark.asyncio
async def test_groq_non_retryable_401_fails_fast():
    unauth_resp = MagicMock()
    unauth_resp.status_code = 401
    unauth_resp.headers = {}
    unauth_resp.json.return_value = {"error": {"message": "Invalid API Key"}}

    mock_client = MagicMock()
    mock_client.post = AsyncMock(return_value=unauth_resp)

    with pytest.raises(GroqAPIError) as exc_info:
        await post_groq_chat_with_retry(
            mock_client,
            "bad-key",
            {"model": "test", "messages": []},
            max_retries=3,
        )

    assert mock_client.post.call_count == 1
    assert exc_info.value.status_code == 401
    assert exc_info.value.retryable is False


@pytest.mark.asyncio
async def test_batch_sentiment_partial_failure_does_not_fabricate_neutral():
    ok_resp = MagicMock()
    ok_resp.status_code = 200
    ok_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": json.dumps({
                        "results": [
                            {"label": "POSITIVE", "score": 0.95},
                            {"label": "NEGATIVE", "score": 0.91},
                        ]
                    })
                }
            }
        ]
    }
    err_resp = MagicMock()
    err_resp.status_code = 429
    err_resp.headers = {}
    err_resp.json.return_value = {"error": {"message": "OTPM exceeded"}}

    with patch("providers.llm.groq_resilience.httpx.AsyncClient") as client_cls, \
         patch("providers.llm.groq_resilience.asyncio.sleep", new=AsyncMock()):
        client_inst = client_cls.return_value.__aenter__.return_value
        # Batch 1 succeeds, Batch 2 fails across retries
        client_inst.post = AsyncMock(side_effect=[ok_resp, err_resp, err_resp])

        outcome = await run_groq_sentiment_batches(
            ["love it", "hate it", "text three", "text four"],
            "fake-key",
            batch_size=2,
            max_concurrency=1,
            batch_delay=0.0,
        )

    assert outcome.partial is True
    assert len(outcome.predictions) == 2
    assert outcome.failed_count == 2
    assert outcome.predictions[0]["label"] == "POSITIVE"
    assert outcome.predictions[1]["label"] == "NEGATIVE"
    assert len(outcome.warnings) == 1


@pytest.mark.asyncio
async def test_batch_sentiment_total_failure_raises_instead_of_neutral():
    err_resp = MagicMock()
    err_resp.status_code = 429
    err_resp.headers = {}
    err_resp.json.return_value = {"error": {"message": "OTPM exceeded"}}

    with patch("providers.llm.groq_resilience.httpx.AsyncClient") as client_cls, \
         patch("providers.llm.groq_resilience.asyncio.sleep", new=AsyncMock()):
        client_inst = client_cls.return_value.__aenter__.return_value
        client_inst.post = AsyncMock(return_value=err_resp)

        with pytest.raises(GroqRateLimitError):
            await run_groq_sentiment_batches(
                ["text one", "text two"],
                "fake-key",
                batch_size=2,
                max_concurrency=1,
                batch_delay=0.0,
            )


@pytest.mark.asyncio
async def test_sentiment_tool_reports_failed_on_rate_limit():
    with patch("tools.sentiment_tool.decrypt_key", return_value="fake-key"), \
         patch("tools.sentiment_tool.load_df", return_value=pd.DataFrame({"review": ["great", "awful"]})), \
         patch("tools.sentiment_tool._run_groq_sentiment_async", side_effect=GroqRateLimitError("Groq API returned HTTP 429", status_code=429, retryable=True)), \
         patch("tools.sentiment_tool.SessionLocal") as mock_db:
        session_inst = MagicMock()
        mock_db.return_value.__enter__.return_value = session_inst
        key_rec = MagicMock(encrypted_key=b"enc")
        file_rec = MagicMock(file_type="csv", original_name="reviews.csv", file_path="x")
        session_inst.query.return_value.filter.return_value.first.side_effect = [key_rec, file_rec]

        tool = SentimentTool()
        result = await tool.execute(
            ToolRequest(
                investigation_id=uuid.uuid4(),
                user_id=uuid.uuid4(),
                source_refs=[uuid.uuid4()],
                query="Analyze review sentiment",
                normalized_parameters={"text_column": "review"},
            )
        )

    assert result.status == "failed"
    assert "429" in result.safe_error_information


@pytest.mark.asyncio
async def test_executor_preserves_partial_when_one_tool_rate_limited():
    mock_db = MagicMock()
    executor = ToolExecutor(mock_db)
    executor.evidence_builder = MagicMock()
    executor.evidence_builder.build_from_tool_result.return_value = [str(uuid.uuid4())]

    state = ExecutionState(
        investigation_id=str(uuid.uuid4()),
        user_id=str(uuid.uuid4()),
        execution_id=str(uuid.uuid4()),
        query="Revenue and sentiment",
        execution_plan=ExecutionPlan(
            steps=[
                ExecutionPlanStep(step_id="step-1", tool_id="structured_sql", source_ids=[str(uuid.uuid4())]),
                ExecutionPlanStep(step_id="step-2", tool_id="sentiment_analysis", source_ids=[str(uuid.uuid4())]),
            ]
        ),
    )

    ok_tool = MagicMock(tool_id="structured_sql")
    ok_tool.execute = AsyncMock(
        return_value=ToolResult(
            status="completed",
            evidence_candidates=[{"evidence_type": "sql_result", "content_excerpt": "Total: 100"}],
        )
    )
    rate_limited_tool = MagicMock(tool_id="sentiment_analysis")
    rate_limited_tool.execute = AsyncMock(
        return_value=ToolResult(status="failed", safe_error_information="Groq API returned HTTP 429")
    )

    with patch("orchestration.executor.registry.get_tool", side_effect=[ok_tool, rate_limited_tool]):
        out_state = await executor.execute_plan(state)

    assert out_state.status == "PARTIAL"
    assert len(out_state.evidence_ids) == 1
    assert any(tr.status == "failed" for tr in out_state.tool_runs)
