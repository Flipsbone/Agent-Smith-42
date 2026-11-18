from enum import Enum

from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel

from agent_common.enums import Role
from agent_common.errors import AgentError


class AgentMsg(Enum):
    MAX_ITERATIONS = "Max iterations reached without calling final_answer."
    DEFAULT_ASSERT_ERROR = "AssertionError: test condition returned False."
    CONFIG_FAILURE = "Configuration failure: {error}"


class Message(BaseModel):
    role: Role
    content: str | None = None
    reasoning: str | None = None

    def to_openai(self) -> ChatCompletionMessageParam:
        content = self.content or ""
        match self.role:
            case Role.SYSTEM:
                return {"role": "system", "content": content}
            case Role.USER:
                return {"role": "user", "content": content}
            case Role.ASSISTANT:
                return {"role": "assistant", "content": content}
            case _:
                raise AgentError("Invalid Role type.")


class TextMessage(Message):
    content: str
