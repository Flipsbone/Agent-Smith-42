from collections.abc import Iterator
from typing import Any, Protocol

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
    def _find_format(url: str) -> str: ...

    @staticmethod
    def _list_api_keys() -> list[str]: ...

    def _get_next_api_key(self) -> str: ...

    def _save_step(self, response: Any, elapsed_t: float) -> None: ...

    def call_llm(self, messages: list[Message]) -> Message: ...
