
from pydantic import BaseModel


class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class Message(BaseModel):
    role: str
    content: str | None


class Choice(BaseModel):
    index: int
    message: Message


class MyResponse(BaseModel):
    id: str
    model: str
    choices: list[Choice]
    usage: Usage
