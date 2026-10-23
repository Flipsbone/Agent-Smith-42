
import logging
from os import environ
from json import dumps
from enum import Enum, auto
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import Iterator, Any
from requests import post, get, RequestException

from ..models import Response
from ..errors import LLMClientError

logger = logging.getLogger(__name__)


class Role(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class Message(BaseModel):
    role: str = Role
    content: str


class LLMParamaters(BaseModel):
    model: str
    messages: list[Message]
    temperature: int
    max_tokens: int
    top_p: float
    frequency_penalty: int
    presence_penalty: int
    stop: list[str] = ["<end_code>"]


class LLMClient:
    # must handle max repetition, tokens limits, keys switching

    def __init__(
            self,
            model: str = "openrouter/free",
            url: str = 'https://openrouter.ai/api/v1/chat/completions'
            ) -> None:
        load_dotenv()
        self.model: str = model
        self.url: str = url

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

    def set_system_prompt(self, system_prompt: str) -> None:
        self.system_prompt = system_prompt

    def set_model(self, model: str) -> None:
        self.model = model

    def _list_api_keys(self) -> list[str]:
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

    def _check_connection(self) -> bool:
        try:
            get(self.url, timeout=10)
        except RequestException:
            return False
        else:
            return True

    def _build_request(self, messages: list[Message]) -> dict[str, Any]:
        self.parameters.messages = messages
        headers = {"Authorization": f"Bearer {self.api_key}"}
        parameters = self.parameters.model_dump(mode="json")

        return {
            "url": self.url,
            "headers": headers,
            "json": parameters
            }

    def call_llm(self, messages: list[Message]) -> str:
        if not self._check_connection():
            raise LLMClientError(f"Can't connect to {self.url}.")

        request = post(**self._build_request(messages))

        if request.ok:
            response = Response.model_validate_json(request.content)
            return str(response.choices[0].message.content)
        else:
            raise LLMClientError(
                f"(Code {request.status_code}) : {request.text}")


if __name__ == "__main__":
    client = LLMClient()
    message = Message(
        role=Role.USER,
        content="write a python function block that print hello bcondemax."
        )

    answer = client.call_llm([message])
    print(answer)
