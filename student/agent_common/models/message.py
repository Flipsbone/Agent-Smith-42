from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel
from enum import Enum
from agent_common.models.role import Role


class CommonMsg(Enum):
    MAX_ITERATIONS = "Max iterations reached without calling final_answer."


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
