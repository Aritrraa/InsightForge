import json
import os
import pytest
from unittest.mock import AsyncMock, MagicMock

from sentiment.sentiment_router import _process_batch


@pytest.mark.asyncio
async def test_process_batch_uses_env_groq_model(monkeypatch):
    """Ensure _process_batch resolves GROQ_MODEL via top-level os import cleanly."""
    monkeypatch.setenv("GROQ_MODEL", "llama-3.1-8b-instant")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": json.dumps({
                        "results": [
                            {"label": "POSITIVE", "score": 0.96},
                            {"label": "NEGATIVE", "score": 0.88},
                        ]
                    })
                }
            }
        ]
    }

    mock_client = MagicMock()
    mock_client.post = AsyncMock(return_value=mock_response)

    results = await _process_batch(
        mock_client,
        ["Great product!", "Poor packaging."],
        "dummy-key",
    )

    assert len(results) == 2
    assert results[0]["label"] == "POSITIVE"
    assert results[1]["label"] == "NEGATIVE"
    called_payload = mock_client.post.call_args.kwargs["json"]
    assert called_payload["model"] == os.getenv("GROQ_MODEL")
