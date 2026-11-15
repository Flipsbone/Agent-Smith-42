
from agent_common import SWEBenchTaskInput

from enum import Enum, auto
from pydantic import BaseModel
from openai.types.chat import ChatCompletionMessageParam


class Role(str, Enum):
    SYSTEM = auto()
    USER = auto()
    ASSISTANT = auto()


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


NO_ANSWER = Message(
    role=Role.USER,
    content="Observation: your previous response was empty. "
            "Reply with one ```python code block.",
)
NO_CODE = Message(
    role=Role.USER,
    content="Observation: no ```python code block was found. "
            "Reply with exactly one ```python code block.",
)
NO_OUTPUT = Message(
    role=Role.USER,
    content="Observation: the code ran without errors but printed nothing. "
            "Continue, or call final_answer(...) if the fix is verified.",
)

SYSTEM_PROMPT = """
You are an autonomous software engineering agent. You must fix a \
GitHub issue in a Python repository (SWE-bench task).

How you work

You work in a loop. At each turn, reply with exactly ONE ```python code \
block. It is executed in a sandbox, and you receive stdout and stderr as an \
observation. Tools are Python functions that you call from inside this \
block. If your code fails, read the error, fix it and retry.

Workflow

1. Explore: locate the files and code related to the issue.
2. Reproduce: run a small script showing the bug, if feasible.
3. Fix: make the smallest change that resolves the root cause.
4. Verify: re-run your script or the relevant tests.
5. Finish: call final_answer(patch) with the complete patch.

Rules

- Never guess file contents or invent execution results; inspect first.
- Keep changes minimal; do not modify unrelated code or existing tests.
- Do not call final_answer before you have verified the fix.
- Outside the code block, write at most one short sentence of reasoning.

Available tools:

"""


def system_message(tools_doc: str) -> Message:
    return Message(role=Role.SYSTEM, content=f"{SYSTEM_PROMPT}\n{tools_doc}")


def task_message(task: SWEBenchTaskInput) -> Message:
    return Message(
        role=Role.USER,
        content=(
            f"# Task: {task.instance_id}\n"
            f"Repository: {task.repo}\n\n"
            f"## Issue\n{task.problem_statement}\n\n"
            f"## Hints\n{task.hints_text}"
        )
    )


def observation_message(stdout: str) -> Message:
    return Message(
        role=Role.USER,
        content=f"Observation:\n```\n{stdout}\n```",
    )


def crash_message(stderr: str, stdout: str) -> Message:
    content = (
        "Observation: your code raised an error.\n"
        f"stderr:\n```\n{stderr}\n```\n"
    )
    if stdout:
        content += f"stdout:\n```\n{stdout}\n```\n"
    content += "Fix it and retry."
    return Message(role=Role.USER, content=content)
