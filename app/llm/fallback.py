import logging
import os

from app.llm.gemini import GeminiClient
from app.llm.groq import GroqClient

logger = logging.getLogger(__name__)


class FallbackClient:
    """Try the primary LLM; if it fails, use the secondary one."""

    def __init__(self, primary, secondary):
        self.primary = primary
        self.secondary = secondary
        self._primary_down = False

    def generate(self, prompt: str) -> str:
        if not self._primary_down:
            try:
                return self.primary.generate(prompt)
            except Exception as err:
                logger.warning(
                    "Primary LLM failed (%s); switching to fallback",
                    type(err).__name__,
                )
                self._primary_down = True
        return self.secondary.generate(prompt)

def build_llm():
    """Gemini first; add Groq as a backup only if a key is configured."""
    gemini = GeminiClient()
    if os.getenv("GROQ_API_KEY"):
        return FallbackClient(gemini, GroqClient())
    return gemini
