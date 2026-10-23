
import logging
from os import environ
from typing import Iterator
from dotenv import load_dotenv
from requests import post, get

from ..models import Response
from ..errors import LLMClientError

logger = logging.getLogger(__name__)


class LLMClient:
    # must handle max repetition, tokens limits, keys switching

    def __init__(
            self,
            model: str = "openrouter/free",
            url: str = "https://openrouter.ai/api/v1/chat/completions"
            ) -> None:
        load_dotenv()
        self.model = model
        self.url = url
        self.list_api_key: list[str] = self._list_api_key()
        self.api_key_iterator: Iterator[str] = iter(self.list_api_key)

    def _list_api_key(self) -> list[str]:
        api_keys = []

        for k, v in environ.items():
            if k.startswith("API_KEY"):
                api_keys.append(v)

        if not api_keys:
            raise LLMClientError("API_KEY is missing or empty. Check .env")

        return api_keys

    def get_next_api_key(self) -> str:
        try:
            return next(self.api_key_iterator)
        except StopIteration:
            raise LLMClientError("No available API_KEY.")

    @property
    def system_prompt(self) -> str:
        if not self._system_prompt:
            print("be careful, no system prompt has been received to client.")
        return self._system_prompt

    @property
    def api_key(self) -> str:
        if not self._api_key:
            self._api_key: str = self.get_next_api_key()
        return self._api_key

    def set_system_prompt(self, system_prompt: str) -> None:
        self._system_prompt = system_prompt

    def set_model(self) -> None:
        pass

    def _check_connection(self) -> bool:
        request = get(
            'https://openrouter.ai/api/v1/chat/completions',
            timeout=45
        )
        return request.ok

    def call_llm(self, content: str) -> str:
# est-ce-que
        request = post(
            self.url,
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "messages": [
                        {
                            "role": "system",
                            "content": self._system_prompt
                        },
                        {
                            "role": "user",
                            "content": content,
                        }
                    ],
                "temperature": 0,
                "max_tokens": 1000,
                "top_p": 0.1,
                "frequency_penalty": 0,
                "presence_penalty": 0,
                "stop": ["<end_code>"]
                }
        )

        if request.ok:
            response = Response.model_validate_json(request.content)
            return str(response.choices[0].message.content)
        else:
            raise LLMClientError(
                f"(Code {request.status_code}) : {request.text}")


if __name__ == "__main__":
    # from src.extractor.extractor import Extractor
    # extractor = Extractor()

    client = LLMClient(model=)
    print(client.list_api_key)
    # answer = client.call_llm("write a function that print hello_world.")
    # print(answer)
