import logging
from requests import post
from os import environ
from dotenv import load_dotenv
from ..models import Response
from ..errors import LLMClientError

logger = logging.getLogger(__name__)


class LLMClient:
    # must handle max repetition, tokens limits, keys switching

    def __init__(self) -> None:
        load_dotenv()
        self.get_next_api_keys = None
        self.last_input_tokens: int = 0
        self.last_output_tokens: int = 0

    def _change_api_keys(self) -> None:
        pass

    def switch_key(self) -> None:
        pass

    def get_api_key(self) -> str:
        key = environ.get("OPENROUTER_API_KEY")
        if not key:
            raise LLMClientError(
                "OPENROUTER_API_KEY is missing or empty. Check .env file")
        return key

    def get_model(self) -> str:
        return "openrouter/free"

    def call_llm(self, task: str) -> str:
        api_key = self.get_api_key()
        model = self.get_model()

        request = post(
            'https://openrouter.ai/api/v1/chat/completions',
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                        {
                            "role": "system",
                            "content": self.prompt_question
                        },
                        {
                            "role": "user",
                            "content": task,
                        }
                    ],
                "temperature": 0,
                "max_tokens": 1000,
                "top_p": 0.1,
                "frequency_penalty": 0,
                "presence_penalty": 0
                }
        )
        if request.ok:
            response = Response.model_validate_json(request.content)
            return str(response.choices[0].message.content)
        else:
            raise LLMClientError(
                f"(Code {request.status_code}) : {request.text}")


if __name__ == "__main__":
    from src.extractor.extractor import Extractor

    client = LLMClient()
    extractor = Extractor()
    try:
        answer = client.call_llm("write a function that print hello_world.")
    except Exception as error:
        print(f"{error}")
    print(answer)
