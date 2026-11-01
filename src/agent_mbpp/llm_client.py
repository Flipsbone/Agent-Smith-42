
import logging
import os
import time
from collections.abc import Iterator
from typing import Any

import dotenv
from pydantic import ValidationError
from requests import RequestException, Response, Session

from src.errors import LLMClientError
from src.models.llm_client_model import (
    ActionOnError,
    ErrorResponse,
    LLMParamaters,
    Message,
    MyResponse,
    Role,
)
from src.models.step_metrics import StepMetrics

logger = logging.getLogger(__name__)


class LLMClient:

    # model: str = "google/gemma-4-26b-a4b-it:free",
    # to see because not wokring fow now

    def __init__(
            self,
            model: str = "openrouter/free",
            url: str = "https://openrouter.ai/api/v1/chat/completions",
            max_retries: int = 3
            ) -> None:
        dotenv.load_dotenv()

        self.model: str = model if model else "openrouter/free"
        if not url:
            self.url = "https://openrouter.ai/api/v1/chat/completions"
        else:
            self.url = url
        self.max_retries: int = max_retries

        self.total_requests: int = 0
        self.session: Session = Session()
        self.steps: list[StepMetrics] = []
        self.parameters: LLMParamaters = self._init_parameters()
        self.api_key_iterator: Iterator[str] = iter(self._list_api_keys())
        self.api_key: str = self._get_next_api_key()

    def _init_parameters(self) -> LLMParamaters:
        return LLMParamaters(
            model=self.model,
            messages=[],
            temperature=0,
            max_tokens=1000,
            top_p=0.1,
            frequency_penalty=0,
            presence_penalty=0,
            stop=["<end_code>"]
            )

    @staticmethod
    def _list_api_keys() -> list[str]:
        api_keys: list[str] = []

        for k, v in sorted(os.environ.items(), key=lambda x: x[0]):
            if k.startswith("API_KEY") and v.strip():
                api_keys.append(v)

        if not api_keys:
            raise LLMClientError("API_KEY is missing or empty. Check .env")

        return api_keys

    @staticmethod
    def _extract_error(response: Response) -> str:
        try:
            return ErrorResponse.model_validate_json(
                response.content).error.message
        except ValidationError:
            print("code is not used.")
            return response.text

    def _get_next_api_key(self) -> str:
        try:
            return next(self.api_key_iterator)
        except StopIteration:
            raise LLMClientError("No available API_KEY.") from None

    def _build_request(self, messages: list[Message]) -> dict[str, Any]:
        self.parameters.messages = messages
        headers = {"Authorization": f"Bearer {self.api_key}"}
        parameters = self.parameters.model_dump(mode="json")

        return {
            "url": self.url,
            "headers": headers,
            "json": parameters,
            "timeout": (5, 60)
            }

    def _handle_error(self, response: Response) -> ActionOnError:
        status = response.status_code
        error_msg = self._extract_error(response)

        if status in {401, 402, 429}:
            logger.warning(f"Code {status} ({error_msg}) -> switching API key")
            return ActionOnError.SWITCH_KEY

        elif 500 <= status < 600 or status == 408:
            logger.warning(f"Code {status} ({error_msg}) -> server error")
            return ActionOnError.RETRY

        raise LLMClientError(f"(Code {status}): {error_msg}")

    def _save_step(self, response: MyResponse, time: float) -> None:
        step = StepMetrics(
            step=0,
            input_tokens=response.usage.prompt_tokens,
            output_tokens=response.usage.completion_tokens,
            request_time_ms=time,
            api_url=self.url
        )
        self.steps.append(step)

    def _attempt(self, messages: list[Message]) -> ActionOnError | Response:
        self.total_requests += 1

        try:
            response = self.session.post(**self._build_request(messages))
        except RequestException as e:
            logger.warning("Network error: %s", e)
            return ActionOnError.RETRY

        if response.ok:
            return response

        return self._handle_error(response)

    def _post_with_retry(self, messages: list[Message]) -> Response:
        retries = 0

        while retries < self.max_retries:
            match self._attempt(messages):
                case Response() as response:
                    return response

                case ActionOnError.RETRY:
                    retries += 1
                    logger.warning(f"Retry ({retries}/{self.max_retries})")

                case ActionOnError.SWITCH_KEY:
                    self.api_key = self._get_next_api_key()

        raise LLMClientError(f"Max retries ({self.max_retries}) exceeded.")

    def call_llm(self, messages: list[Message]) -> Message | None:
        start = time.time()
        http_response: Response = self._post_with_retry(messages)

        try:
            response = MyResponse.model_validate_json(http_response.content)
            self._save_step(response, (time.time() - start))
            logger.debug(
                "Response:\n%s",
                response.model_dump_json(indent=4)
            )
        except ValidationError as e:
            for error in e.errors():
                field = ".".join(map(str, error["loc"]))
                message = error["msg"]

            logger.warning(f"Invalid API response format: {field}: {message}")
            return None

        if not response.choices:
            logger.warning("Empty choices list received.")
            return None

        return response.choices[0].message


if __name__ == "__main__":
    client = LLMClient()
    message = Message(
        role=Role.USER,
        content="write a python function block that print hello bcondemax."
        )

    answer = client.call_llm([message])
    print(answer)
