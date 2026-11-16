from enum import Enum
from agent_mbpp.models.llm_client_model import Message, Role


class Prompt(Enum):

    SYSTEM_PROMPT = (
        "detailed thinking off\n"
        "/no_think\n"
        "You are an autonomous Python agent solving MBPP tasks.\n"
        "STRICT RULES:\n"
        "1. CODE FIRST: Do NOT think or analyze. Write ONLY your "
        "```python ... ``` code block immediately.\n"
        "2. NO explanations, NO comments, NO docstrings.\n"
        "3. Preserve exact function names and signatures.\n"
        "4. Use tool : {tool} to call assert"
        "4. Once all tests pass, finalize by calling `final_answer(code_string)`."
    )

    TASK = (
        "Task: {definition}\n"
        "Signature:\n"
        "{signature}\n"
        "Example test:\n"
        "{test}"
    )

    CODE_BLOCK = "```python\n{code}\n```"

    NO_ANSWER = (
        "[FORMAT ERROR] Your previous response was empty.\n"
        "Action Required: Output ONLY a valid ```python ... ``` block."
    )

    NO_CODE = (
        "[FORMAT ERROR] No valid ```python ... ``` code block was found "
        "in your response.\n"
        "{context}"
        "Action Required: Output ONLY the complete ```python ... ``` "
        "code block immediately."
    )

    CODE_CRASH = (
        "[EXECUTION CRASH] Your Python code crashed during execution.\n"
        "Previous Code:\n```python\n{code}\n```\n"
        "Stderr:\n{stderr}\n"
        "Stdout:\n{stdout}\n"
        "Action Required: Write the corrected ```python ... ``` code block "
        "immediately without long analysis."
    )

    ASSERT_CRASH = (
        "[TEST FAILURE] Your code failed an assertion test.\n"
        "Previous Code:\n```python\n{code}\n```\n"
        "Failed Test:\n{test}\n"
        "Traceback / Error:\n{error}\n"
        "Action Required: Fix the logic and write the updated "
        "```python ... ``` code block immediately first."
    )

    ASSERT_PASSED = (
        "[SUCCESS] All assertion tests passed.\n"
        "Action Required: Submit now by outputting ONLY this exact block "
        "without modifying the code:\n"
        "```python\n"
        "final_answer({code!r})\n"
        "```"
    )

    FINAL_ANSWER_CRASH = (
        "[SUBMISSION ERROR] `final_answer` was not called.\n"
        "Your algorithm ALREADY passed all tests. DO NOT rewrite it.\n"
        "Action Required: Output ONLY this exact block to finish:\n"
        "```python\n"
        "final_answer({code!r})\n"
        "```"
    )


def system_message(tools_doc: str) -> Message:
    return Message(role=Role.SYSTEM, content=f"{SYSTEM_PROMPT}\n{tools_doc}")


class AgentMsg(Enum):
    MAX_ITERATIONS = "Max iterations reached without calling final_answer."
    DEFAULT_ASSERT_ERROR = "AssertionError: test condition returned False."
    CONFIG_FAILURE = "Configuration failure: {error}"
