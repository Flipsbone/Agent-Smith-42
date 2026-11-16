import os
from collections.abc import Iterator
from typing import Any, Protocol

from agent_common.enums import ApiKeyFormat, ApiUrl
from agent_common.errors import LLMClientError
from agent_common.models import Message, StepMetrics


class Client(Protocol):
    model: str
    url: str
    max_retries: int

    total_requests: int
    steps: list[StepMetrics]
    api_key_iterator: Iterator[str]
    api_key: str

    @staticmethod
    def find_format(url: str) -> str:
        match url:
            case ApiUrl.MISTRAL.value:
                return ApiKeyFormat.MISTRAL.value
            case ApiUrl.GOOGLE.value:
                return ApiKeyFormat.GOOGLE.value
            case ApiUrl.OPENROUTER.value:
                return ApiKeyFormat.OPENROUTER.value
            case _:
                raise LLMClientError("Unknown Provider.")

    @staticmethod
    def _list_api_keys(key_format: str) -> list[str]:
        api_keys: list[str] = []

        for k, v in sorted(os.environ.items(), key=lambda x: x[0]):
            if k.startswith(key_format) and v.strip():
                api_keys.append(v.strip())

        if not api_keys:
            raise LLMClientError("API_KEY is missing or empty. Check .env")

        return api_keys

    def _get_next_api_key(self) -> str:
        try:
            api_key = next(self.api_key_iterator)
            return api_key

        except StopIteration:
            raise LLMClientError("No available API_KEY left.") from None

    def _save_step(self, response: Any, elapsed_t: float) -> None: ...

    def call_llm(self, messages: list[Message]) -> Message: ...
