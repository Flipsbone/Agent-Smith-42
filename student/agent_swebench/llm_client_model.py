
from enum import Enum, auto
from pydantic import BaseModel
from openai.types.chat import ChatCompletionMessageParam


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

    def to_openai(self) -> ChatCompletionMessageParam:
        content = self.content or ""
        match self.role:
            case Role.SYSTEM:
                return {"role": "system", "content": content}
            case Role.USER:
                return {"role": "user", "content": content}
            case Role.ASSISTANT:
                return {"role": "assistant", "content": content}


class LLMParamaters(BaseModel):
    model: str
    messages: list[Message]
    temperature: float
    max_tokens: int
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
