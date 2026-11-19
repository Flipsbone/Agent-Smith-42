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
            "You are a Python agent solving MBPP tasks in a sandbox.\n"
            f"Tools:\n{tools_doc}\n"
            "Built-in: final_answer(code: str) -> None\n"
            "Variables persist across turns.\n\n"
            "RULES:\n"
            "1. Output ONLY one ```python ... ``` block.\n"
            "2. Assign your function to `code = '''...'''` and run "
            "`print(run_tests(code=code, test_list=...))`.\n"
            "3. Do NOT call `final_answer` before tests pass.\n"
            "4. Once tests pass, output ONLY:\n"
            "```python\n"
            "final_answer(code)\n"
            "```"
        )

    @classmethod
    def task(cls, task: MBPPTaskInput) -> TextMessage:
        return cls._msg(
            Role.USER,
            f"Task: {task.task_definition}\n"
            "Signature:\n"
            f"{task.function_definition}\n"
            f"test_list = {task.test_list}"
        )

    @classmethod
    def no_answer(cls) -> TextMessage:
        return cls._msg(
            Role.USER,
            "[FORMAT ERROR] Empty response.\n"
            "Output ONLY one ```python ... ``` block."
        )

    @classmethod
    def no_code(cls, context: str = "") -> TextMessage:
        context_block = f"{context.rstrip()}\n" if context else ""
        return cls._msg(
            Role.USER,
            "[FORMAT ERROR] No ```python ... ``` block found.\n"
            f"{context_block}"
            "Output ONLY one ```python ... ``` block."
        )

    @classmethod
    def code_crash(cls, code: str, stderr: str, stdout: str) -> TextMessage:
        return cls._msg(
            Role.USER,
            "[EXECUTION CRASH] Your Python code crashed during execution.\n"
            f"Previous Code:\n{cls.code_block(code)}\n"
            f"Stderr:\n{cls._tail(stderr)}\n"
            f"Stdout:\n{cls._tail(stdout)}\n"
            "Fix `code` and run "
            "`print(run_tests(code=code, test_list=...))`."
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
            "[TESTS PASSED] Submit now. Output ONLY:\n"
            f"{cls._final_answer_block(code)}"
        )

    @classmethod
    def final_answer_crash(cls, code: str) -> TextMessage:
        return cls._msg(
            Role.USER,
            "[SUBMISSION ERROR] Tests already passed. Output ONLY:\n"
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
