
from enum import Enum, auto
from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: int | str | None = None
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class ActionOnError(Enum):
    SWITCH_KEY = auto()
    RETRY = auto()


class Role(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class Message(BaseModel):
    role: Role
    content: str | None = None
    reasoning: str | None = Field(default=None)


class LLMParamaters(BaseModel):
    model: str
    messages: list[Message]
    temperature: int
    max_tokens: int
    top_p: float
    frequency_penalty: int
    presence_penalty: int
    stop: list[str] = ["<end_code>"]


class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class Choice(BaseModel):
    index: int
    message: Message


class MyResponse(BaseModel):
    id: str
    model: str
    choices: list[Choice]
    usage: Usage
