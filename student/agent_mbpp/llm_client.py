import os
import time
import dotenv
import logging
import uuid
from enum import Enum
from typing import Any

from collections.abc import Iterator
from pydantic import ValidationError
from requests import HTTPError, RequestException, Response, Session

from agent_mbpp.errors.exceptions import LLMClientError
from agent_mbpp.models.step_metrics import StepMetrics
from agent_mbpp.models.llm_client_model import (
    ActionOnError,
    ErrorResponse,
    LLMParamaters,
    Message,
    MyResponse,
    ReasoningConfig,
    Role,
)

logger = logging.getLogger(__name__)


class ApiUrl(Enum):
    MISTRAL = "https://api.mistral.ai/v1/chat/completions"
    OPENROUTER = "https://openrouter.ai/api/v1/chat/completions"
    GOOGLE = "https://generativelanguage.googleapis.com" \
        "/v1beta/openai/chat/completions"


class DefaultModel(Enum):
    MISTRAL = "codestral-latest"
    OPENROUTER = "openrouter/free"
    GOOGLE = "gemini-3.5-flash"


class ApiKeyFormat(Enum):
    MISTRAL = "MISTRAL_API_KEY"
    OPENROUTER = "OPENROUTER_API_KEY"
    GOOGLE = "GOOGLE_API_KEY"


class LLMClient:

    def __init__(
        self,
        model: str = DefaultModel.OPENROUTER.value,
        url: str = ApiUrl.OPENROUTER.value,
        max_tokens: int = 1000,
        output_token_limit: int = 1500,
        max_retries: int = 3
    ) -> None:
        dotenv.load_dotenv()

        self.model: str = model
        self.url: str = url
        self.max_retries: int = max_retries
        self.max_tokens: int = max_tokens
        self.output_token_limit: int = output_token_limit
        self.total_requests: int = 0
        self.steps: list[StepMetrics] = []
        self.session_id: str = str(uuid.uuid4())
        self.payload: LLMParamaters = self._init_payload()

        self.session: Session = Session()
        self.api_key_iterator: Iterator[str] = iter(
            self._list_api_keys(
                self.find_format(url)
            )
        )
        self.api_key: str = self._get_next_api_key()

    @staticmethod
    def find_format(url: str) -> str:
        if url == ApiUrl.MISTRAL.value:
            return ApiKeyFormat.MISTRAL.value
        elif url == ApiUrl.GOOGLE.value:
            return ApiKeyFormat.GOOGLE.value
        elif url == ApiUrl.OPENROUTER.value:
            return ApiKeyFormat.OPENROUTER.value
        else:
            raise LLMClientError("Unkown Provider please correct")

    def _init_payload(self) -> LLMParamaters:
        session_id: str | None = None
        reasoning_cfg: ReasoningConfig | None = None
        effort: str | None = None
        if "openrouter.ai" in self.url:
            session_id = self.session_id
            reasoning_cfg = ReasoningConfig(
                effort="minimal",
                exclude=False
            )
        elif "googleapis.com" in self.url:
            effort = "low"

        return LLMParamaters(
            model=self.model,
            messages=[],
            temperature=0,
            max_tokens=self.max_tokens,
            session_id=session_id,
            reasoning=reasoning_cfg,
            reasoning_effort=effort,
        )

    @staticmethod
    def _list_api_keys(key_format: str) -> list[str]:
        api_keys: list[str] = []

        for k, v in sorted(os.environ.items(), key=lambda x: x[0]):
            if k.startswith(key_format) and v.strip():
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
            return response.text or ""

    def _get_next_api_key(self) -> str:
        try:
            api_key = next(self.api_key_iterator)
            self.session.headers["Authorization"] = f"Bearer {api_key}"
            return api_key
        except StopIteration:
            raise LLMClientError("No available API_KEY.")

    def _remaining_output_budget(self) -> int:
        used = sum(step.output_tokens for step in self.steps)
        remaining = self.output_token_limit - used
        if remaining < 42:
            raise LLMClientError(
                "Output token budget exhausted"
                f"{used}/{self.output_token_limit}."
            )
        return min(self.max_tokens, remaining)

    def _sync_token_limits(self) -> None:
        budget = self._remaining_output_budget()
        self.payload.max_tokens = budget

    def _build_request(self, messages: list[Message]) -> dict[str, Any]:
        self.payload.messages = messages
        self._sync_token_limits()
        payload = self.payload.model_dump(mode="json", exclude_none=True)
        import json
        logger.info(json.dumps(payload, indent=4))

        return {
            "url": self.url,
            "json": payload,
            "timeout": (5, 60)
            }

    def _handle_error(self, response: Response) -> ActionOnError:
        status = response.status_code
        error_msg = self._extract_error(response)

        match status:
            case 401 | 402 | 429:
                logger.warning(f"Code {status} ({error_msg}) -> switch key")
                return ActionOnError.SWITCH_KEY

            case _ if 500 <= status < 600 or status == 408:
                logger.warning(f"Code {status} ({error_msg}) -> server error")
                return ActionOnError.RETRY

            case _:
                raise LLMClientError(f"(Code {status}): {error_msg}")

    def _save_step(self, response: MyResponse, elapsed_time: float) -> None:
        step = StepMetrics(
            step=len(self.steps) + 1,
            input_tokens=response.usage.prompt_tokens,
            output_tokens=response.usage.completion_tokens,
            request_time_ms=elapsed_time,
            api_url=self.url
        )
        self.steps.append(step)

    def _attempt(self, messages: list[Message]) -> ActionOnError | Response:
        self.total_requests += 1

        try:
            response = self.session.post(**self._build_request(messages))
            response.raise_for_status()
            return response

        except HTTPError as e:
            if e.response is not None:
                return self._handle_error(e.response)
            raise LLMClientError("HTTP error")

        except RequestException as e:
            logger.warning(f"Network error: {e}")
            return ActionOnError.RETRY

    def _post_with_retry(self, messages: list[Message]) -> Response:
        retries = 0

        while retries < self.max_retries:
            match self._attempt(messages):
                case Response() as response:
                    return response

                case ActionOnError.RETRY:
                    retries += 1
                    logger.warning(f"Retry ({retries}/{self.max_retries})")
                    if retries < self.max_retries:
                        time.sleep(2)

                case ActionOnError.SWITCH_KEY:
                    self.api_key = self._get_next_api_key()

        raise LLMClientError(f"Max retries ({self.max_retries}) exceeded.")

    def _parse_response(self, http_response: Response) -> MyResponse | None:
        try:
            return MyResponse.model_validate_json(http_response.content)
        except ValidationError as e:
            for error in e.errors():
                field = ".".join(map(str, error["loc"]))
                msg = error["msg"]
                logger.warning(f"Invalid API response format: {field}: {msg}")
            return None

    def call_llm(self, messages: list[Message]) -> Message | None:
        start = time.time()
        http_response: Response = self._post_with_retry(messages)

        response = self._parse_response(http_response)
        if response is None:
            return None

        self._save_step(response, (time.time() - start))
        logger.debug(f"Response:\n {response.model_dump_json(indent=4)}")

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
