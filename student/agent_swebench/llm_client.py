import logging
import os
import time
from collections.abc import Iterator

import dotenv
from agent_common import LLMClientError, StepMetrics
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI
from openai.types.chat import ChatCompletion

from agent_swebench.llm_client_model import Message, Role

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self, model: str, url: str, max_retries: int = 1) -> None:
        dotenv.load_dotenv()

        self.model: str = model
        self.url: str = url
        self.max_retries: int = max_retries

        self.total_requests: int = 0
        self.steps: list[StepMetrics] = []

        self.api_key_iterator: Iterator[str] = iter(self._list_api_keys())
        self.api_key: str = self._get_next_api_key()
        self.client: OpenAI = self._create_client(self.api_key)

    def _create_client(self, api_key: str) -> OpenAI:
        base_url = self.url.rstrip("/")
        if base_url.endswith("/chat/completions"):
            base_url = base_url.removesuffix("/chat/completions")

        return OpenAI(
            base_url=base_url,
            api_key=api_key,
            max_retries=self.max_retries,
            timeout=60,
        )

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
            raise LLMClientError("No available API_KEY left.") from None

    @staticmethod
    def _extract_content(response: ChatCompletion) -> str:
        error = getattr(response, "error", None)
        if error:
            raise LLMClientError(f"OpenRouter error in response body: {error}")
        if not response.choices:
            raise LLMClientError("Empty response: no choices returned.")

        choice = response.choices[0]
        if choice.finish_reason == "length":
            logger.warning("Truncated response (finish_reason=length).")
        if choice.message.content is None:
            raise LLMClientError(
                f"No content in response (finish_reason={choice.finish_reason})."
            )
        return choice.message.content

    def _save_step(self, chat: ChatCompletion, elapsed_time: float) -> None:
        step = StepMetrics(
            step=len(self.steps) + 1,
            input_tokens=chat.usage.prompt_tokens,
            output_tokens=chat.usage.completion_tokens,
            request_time_ms=elapsed_time,
            api_url=self.url,
        )
        self.steps.append(step)

    def call_llm(self, messages: list[Message]) -> Message:
        self.total_requests += 1

        while True:
            start = time.perf_counter()
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[m.to_openai() for m in messages],
                )
                content = self._extract_content(response)
                break

            except APIStatusError as error:
                if error.status_code not in {401, 402, 429}:
                    raise LLMClientError(
                        f"API error {error.status_code}: {error.message}"
                    ) from error
                logger.warning("Code %s: switching API key", error.status_code)

                self.api_key = self._get_next_api_key()
                self.client = self._create_client(self.api_key)

            except (APIConnectionError, APITimeoutError) as error:
                raise LLMClientError(f"Network error: {error}") from error

        latency = time.perf_counter() - start
        usage = response.usage
        logger.info(
            "LLM call ok: %.2fs, prompt=%s, completion=%s",
            latency,
            getattr(usage, "prompt_tokens", None),
            getattr(usage, "completion_tokens", None),
        )

        self._save_step(response, latency)

        return Message(role=Role.ASSISTANT, content=content)
