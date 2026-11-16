
from enum import Enum, auto
from pydantic import BaseModel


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
    reasoning: str | None = None


class ReasoningConfig(BaseModel):
    effort: str | None = None  # for Openrouter
    exclude: bool = False


class LLMParamaters(BaseModel):
    model: str
    messages: list[Message]
    temperature: float
    max_tokens: int
    # stop: list[str] = ["<end_code>"]
    session_id: str | None = None
    reasoning: ReasoningConfig | None = None
    reasoning_effort: str | None = None  # for google


class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class Choice(BaseModel):
    index: int
    message: Message
    finish_reason: str | None = None


class MyResponse(BaseModel):
    id: str
    model: str
    choices: list[Choice]
    usage: Usage
