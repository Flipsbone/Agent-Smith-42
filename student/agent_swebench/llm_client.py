import os
import logging
import dotenv

from typing import Iterator
from openai import OpenAI  # type: ignore

from agent_common import LLMClientError, StepMetrics
from agent_swebench.llm_client_model import Message, Role

logger = logging.getLogger(__name__)


class LLMClient:

    def __init__(self, model: str, url: str, max_retries: int = 3) -> None:
        dotenv.load_dotenv()

        self.model: str = model
        self.max_retries: int = max_retries

        self.total_requests: int = 0
        self.steps: list[StepMetrics] = []

        self.api_key_iterator: Iterator[str] = iter(self._list_api_keys())
        self.api_key: str = self._get_next_api_key()
        self.client: OpenAI = OpenAI(base_url=url, api_key=self.api_key)

    @staticmethod
    def _list_api_keys() -> list[str]:
        api_keys: list[str] = []

        for k, v in sorted(os.environ.items(), key=lambda x: x[0]):
            if k.startswith("OPENROUTER_API_KEY") and v.strip():
                api_keys.append(v)

        if not api_keys:
            raise LLMClientError("API_KEY is missing or empty. Check .env")

        return api_keys

    def _get_next_api_key(self) -> str:
        try:
            api_key = next(self.api_key_iterator)
            return api_key

        except StopIteration:
            raise LLMClientError("No available API_KEY left.")

    def call_llm(self, messages: list[Message]) -> Message:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[m.to_openai() for m in messages],
        )

        return Message(
            role=Role.ASSISTANT,
            content=response.choices[0].message.content
        )
