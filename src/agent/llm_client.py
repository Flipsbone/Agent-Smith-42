
import logging
from os import environ
from dotenv import load_dotenv
from typing import Iterator, Any
from requests import post, Response as HttpResponse, RequestException
from pydantic import ValidationError
from ..errors import LLMClientError
from ..models import Response, Role, Message, LLMParamaters, ErrorResponse

logger = logging.getLogger(__name__)


class LLMClient:
    # must handle max repetition, tokens limits, keys switching

    def __init__(
            self,
            model: str = "openrouter/free",
            url: str = 'https://openrouter.ai/api/v1/chat/completions',
            max_retries: int = 3
            ) -> None:
        load_dotenv()
        self.model: str = model
        self.url: str = url
        self.max_retries: int = max_retries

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

    # def set_model(self, model: str) -> None:
    #     self.model = model

    @staticmethod
    def _list_api_keys() -> list[str]:
        api_keys: list[str] = []

        for k, v in sorted(environ.items(), key=lambda x: x[0]):
            if k.startswith("API_KEY") and v.strip():
                api_keys.append(v)

        if not api_keys:
            raise LLMClientError("API_KEY is missing or empty. Check .env")

        return api_keys

    def _get_next_api_key(self) -> str:
        try:
            return next(self.api_key_iterator)
        except StopIteration:
            raise LLMClientError("No available API_KEY.")

    def _build_request(self, messages: list[Message]) -> dict[str, Any]:
        self.parameters.messages = messages
        headers = {"Authorization": f"Bearer {self.api_key}"}
        parameters = self.parameters.model_dump(mode="json")

        return {
            "url": self.url,
            "headers": headers,
            "json": parameters
            }

    @staticmethod
    def _extract_error(response: HttpResponse) -> str:
        try:
            return ErrorResponse.model_validate_json(
                response.content).error.message
        except ValidationError:
            return response.text

    def _send_with_retry(self, messages: list[Message]) -> HttpResponse:
        server_retries = 0

        while server_retries < self.max_retries:
            try:
                api_response = post(**self._build_request(messages))
            except RequestException as e:
                server_retries += 1
                logger.warning(f"Network error ({server_retries}/"
                               f"{self.max_retries}): {e}")
                continue

            if api_response.ok:
                return api_response

            status = api_response.status_code
            error_msg = self._extract_error(api_response)

            if status in (401, 402, 429):
                logger.warning(
                    f"Code {status} ({error_msg}) -> Switching API key.")
                self.api_key = self._get_next_api_key()
                continue

            if status == 408 or (500 <= status < 600):
                server_retries += 1
                logger.warning(
                    f"Code {status} ({error_msg}) -> Server retry"
                    f"({server_retries}/{self.max_retries})."
                )
                continue

            raise LLMClientError(f"(Code {status}) : {error_msg}")

        raise LLMClientError(
            f"Max server retries ({self.max_retries}) exceeded.")

    def call_llm(self, messages: list[Message]) -> str:
        http_response = self._send_with_retry(messages)

        try:
            response = Response.model_validate_json(http_response.content)
        except ValidationError as error:
            logger.warning(f"Invalid API response format: {error}")
            return ""

        if not response.choices:
            logger.warning("Empty choices list received.")
            return ""

        return response.choices[0].message.content or ""


if __name__ == "__main__":
    client = LLMClient()
    message = Message(
        role=Role.USER,
        content="write a python function block that print hello bcondemax."
        )

    answer = client.call_llm([message])
    print(answer)
