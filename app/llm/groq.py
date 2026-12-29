import os
import time

from dotenv import load_dotenv
from groq import APIConnectionError, Groq, InternalServerError, RateLimitError

load_dotenv()

RETRY_DELAYS = (2, 5, 10)


class GroqClient:
    """Same interface as GeminiClient: generate(prompt) -> str."""

    def __init__(self, model: str | None = None):
        self.model = model or os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
        self.client = Groq(api_key=os.environ["GROQ_API_KEY"])

    def generate(self, prompt: str) -> str:
        for delay in (*RETRY_DELAYS, None):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.2,
                )
                return response.choices[0].message.content or ""
            except (RateLimitError, InternalServerError, APIConnectionError):
                if delay is None:
                    raise
                time.sleep(delay)
        raise RuntimeError("unreachable")
