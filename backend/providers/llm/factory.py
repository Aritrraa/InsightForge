from .base import LLMProvider
from .gemini import GeminiProvider
from .groq import GroqProvider

def get_llm_provider(provider_name: str) -> LLMProvider:
    """
    Factory function to return the correct LLMProvider instance based on the provider string.
    """
    provider_name = provider_name.lower()
    if provider_name == "groq":
        return GroqProvider()
    elif provider_name == "gemini":
        return GeminiProvider()
    else:
        # Default to Gemini if unknown
        return GeminiProvider()
