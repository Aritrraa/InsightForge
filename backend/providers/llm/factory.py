from .base import LLMProvider
from .groq import GroqProvider
from .gemini import GeminiProvider

SUPPORTED_LLM_PROVIDERS = ("groq", "gemini")
PLANNED_LLM_PROVIDERS = ("openai",)


def validate_llm_provider(provider: str) -> str:
    """Validate and normalize an LLM provider identifier or raise ValueError."""
    p = (provider or "groq").strip().lower()
    if p in SUPPORTED_LLM_PROVIDERS:
        return p
    if p in PLANNED_LLM_PROVIDERS:
        raise ValueError(
            f"Provider '{p}' is planned and not yet implemented. "
            f"Implemented providers: {', '.join(SUPPORTED_LLM_PROVIDERS)}."
        )
    raise ValueError(
        f"Unsupported LLM provider '{provider}'. "
        f"Implemented providers: {', '.join(SUPPORTED_LLM_PROVIDERS)}."
    )


def get_llm_provider(provider: str) -> LLMProvider:
    p = validate_llm_provider(provider)
    if p == "groq":
        return GroqProvider()
    return GeminiProvider()
