"""
Backward-compatible shim for utils.llm.

All LLM logic has been moved to the Strategy Pattern providers package:
    providers/llm/base.py      - Abstract base class
    providers/llm/groq.py      - Groq provider (with tenacity retry)
    providers/llm/gemini.py    - Gemini provider (with tenacity retry)
    providers/llm/factory.py   - Factory: get_llm_provider(provider_name)

This shim exists to avoid breaking any callers that have not yet
been migrated and will be removed in a future cleanup pass.
"""
from providers.llm.factory import get_llm_provider

async def call_llm(provider: str, api_key: str, system: str, user_msg: str) -> str:
    """Deprecated shim — use get_llm_provider() directly instead."""
    return await get_llm_provider(provider).generate(api_key, system, user_msg)
