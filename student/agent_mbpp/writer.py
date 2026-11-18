from enum import Enum

from agent_common import MBPPTaskInput, TextMessage, Role


class AgentMsg(Enum):
    MAX_ITERATIONS = "Max iterations reached without calling final_answer."
    CONFIG_FAILURE = "Configuration failure: {error}"


class Writer:
    MAX_CHARS = 2000

    @classmethod
    def system(cls, tools_doc: str) -> TextMessage:
        return cls._msg(
            Role.SYSTEM,
            "detailed thinking off\n"
            "/no_think\n"
            "You are an autonomous Python agent solving MBPP tasks.\n"
            f"Available MCP tools:\n{tools_doc}\n"
            "STRICT RULES:\n"
            "1. CODE FIRST: Do NOT think or analyze. Write ONLY your "
            "```python ... ``` code block immediately.\n"
            "2. NO explanations, NO comments, NO docstrings.\n"
            "3. Preserve exact function names and signatures.\n"
            "4. Use tools to test your function.\n"
            "5. Once all tests pass, finalize by calling "
            "`final_answer(code_string)`.",
        )

    @classmethod
    def task(cls, task: MBPPTaskInput) -> TextMessage:
        return cls._msg(
            Role.USER,
            f"Task: {task.task_definition}\n"
            "Signature:\n"
            f"{task.function_definition}\n"
            "Example test:\n"
            f"{task.test_list}"
        )

    @classmethod
    def no_answer(cls) -> TextMessage:
        return cls._msg(
            Role.USER,
            "[FORMAT ERROR] Your previous response was empty.\n"
            "Action Required: Output ONLY a valid ```python ... ``` block."
        )

    @classmethod
    def no_code(cls, context: str = "") -> TextMessage:
        context_block = f"{context.rstrip()}\n" if context else ""
        return cls._msg(
            Role.USER,
            "[FORMAT ERROR] No valid ```python ... ``` code block was found "
            "in your response.\n"
            f"{context_block}"
            "Action Required: Output ONLY the complete ```python ... ``` "
            "code block immediately."
        )

    @classmethod
    def code_crash(cls, code: str, stderr: str, stdout: str) -> TextMessage:
        return cls._msg(
            Role.USER,
            "[EXECUTION CRASH] Your Python code crashed during execution.\n"
            f"Previous Code:\n{cls.code_block(code)}\n"
            f"Stderr:\n{cls._tail(stderr)}\n"
            f"Stdout:\n{cls._tail(stdout)}\n"
            "Action Required: Write the corrected ```python ... ``` code block"
            " immediately without long analysis."
        )

    @classmethod
    def assert_crash(cls, code: str, test: str, stderr: str) -> TextMessage:
        return cls._msg(
            Role.USER,
            "[TEST FAILURE] Your code failed an assertion test.\n"
            f"Previous Code:\n{cls.code_block(code)}\n"
            f"Failed Test:\n{test}\n"
            f"Traceback / Error:\n{cls._tail(stderr)}\n"
            "Action Required: Fix the logic and write the updated "
            "```python ... ``` code block immediately first."
        )

    @classmethod
    def assert_passed(cls, code: str) -> TextMessage:
        return cls._msg(
            Role.USER,
            "[SUCCESS] All assertion tests passed.\n"
            "Action Required: Submit now by outputting ONLY this exact block "
            "without modifying the code:\n"
            f"{cls._final_answer_block(code)}"
        )

    @classmethod
    def final_answer_crash(cls, code: str) -> TextMessage:
        return cls._msg(
            Role.USER,
            "[SUBMISSION ERROR] `final_answer` was not called.\n"
            "Your algorithm ALREADY passed all tests. DO NOT rewrite it.\n"
            "Action Required: Output ONLY this exact block to finish:\n"
            f"{cls._final_answer_block(code)}"
        )

    @classmethod
    def _msg(cls, role: Role, content: str) -> TextMessage:
        return TextMessage(role=role, content=content)

    @classmethod
    def code_block(cls, code: str) -> str:
        return f"```python\n{code}\n```"

    @classmethod
    def _final_answer_block(cls, code: str) -> str:
        return cls.code_block(f"final_answer({code!r})")

    @classmethod
    def _tail(cls, text: str) -> str:
        if len(text) <= cls.MAX_CHARS:
            return text
        return "...[truncated]...\n" + text[-cls.MAX_CHARS:]
