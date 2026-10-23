import json
from requests import post
from os import environ
from dotenv import load_dotenv
from pydantic import BaseModel

from ..errors import LLMClientError


class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class Message(BaseModel):
    role: str
    content: str


class Choice(BaseModel):
    index: int
    message: Message


class Response(BaseModel):
    id: str
    model: str
    choices: list[Choice]
    usage: Usage


class LLMClient:
    # must handle max repetition, tokens limits, keys switching

    def __init__(self) -> None:
        load_dotenv()
        self.get_next_api_keys = None
        self.last_input_tokens: int = 0
        self.last_output_tokens: int = 0
        self.prompt_question = self._build_prompt()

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

    @staticmethod
    def _build_prompt() -> str:
        system_instruction = "You are an agent that solves problems " \
            "by writing Python code. " \
            "At each step, briefly explain your reasoning (Thought), " \
            "then write your code in a Markdown block ```python ... ```" \
            "followed by <end_code>." \
            "Your code will be executed, and you will see the output of" \
            "any print() statements in the next turn." \
            "Variables persist in memory from one turn to the next." \
            "Once you have found the final answer, call the function" \
            "final_answer(your_answer) within your Python code to finish."
        return system_instruction

    def call_llm(self, task: str) -> Response:
        api_key = self.get_api_key()
        model = self.get_model()

        response = post(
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
        if not response.ok:
            raise LLMClientError(
                f"(Code {response.status_code}) : {response.text}")

        return Response.model_validate_json(response.content)


if __name__ == "__main__":
    from src.extractor.extractor import Extractor

    client = LLMClient()
    extractor = Extractor()
    try:
        answer = client.call_llm("write a function that print hello_world.")
    except Exception as error:
        print(f"{error}")
    print(answer)
