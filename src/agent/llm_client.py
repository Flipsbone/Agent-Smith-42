
import requests
from os import environ
from dotenv import load_dotenv
import logging
from ..errors import LLMClientError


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

    def call_llm(self, prompt_system: str, task: str) -> str:
        api_key = self.get_api_key()
        model = self.get_model()

        response = requests.post(
            'https://openrouter.ai/api/v1/chat/completions',
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                        {
                            "role": "system",
                            "content": prompt_system
                        },
                        {
                            "role": "user",
                            "content": task,
                            "temperature": 0,
                            "max_tokens": 1000,
                            "top_p": 0.1,
                            "frequency_penalty": 0,
                            "presence_penalty": 0,
                        }
                    ]
                }
        )

        print(f"status_code: [{response.status_code}]")
        response.raise_for_status()

        # import json
        # print(json.dumps(response.json(), indent=4, ensure_ascii=False))

        return str(response.json()['choices'][0]['message']['content'])


if __name__ == "__main__":
    from src.extractor.extractor import Extractor

    client = LLMClient()
    extractor = Extractor()
    try:
        answer = client.call_llm('', "write a function that print hello_world.")


        
    print(answer)
