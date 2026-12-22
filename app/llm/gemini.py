import logging
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors

load_dotenv()

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "gemini-3.5-flash-lite"
RETRY_DELAYS = (2, 5, 10)  # seconds to wait before each retry


class GeminiClient:
    def __init__(self, model: str | None = None):
        self.model = model or os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
        self._client = genai.Client()

    def generate(self, prompt: str) -> str:
        delays = (*RETRY_DELAYS, None)
        for delay in delays:
            try:
                response = self._client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                )
                return response.text or ""
            except (errors.ServerError, errors.ClientError) as err:
                retryable = isinstance(err, errors.ServerError) or err.code == 429
                if not retryable or delay is None:
                    raise
                logger.warning(
                    "Gemini error %s, retrying in %ss", err.code, delay
                )
                time.sleep(delay)
        return ""
    