
import logging
import time
from collections.abc import Callable
from enum import Enum
from functools import wraps
from typing import Any

from src.agent_mbpp.llm_client import LLMClient
from src.errors import LLMClientError
from src.extractor.extractor import Extractor
from src.models import (
    MBPPTaskInput,
    Message,
    Role,
    SolutionOutput,
    StepMetrics,
)
from src.sandbox.sandbox import AssertOutput, ExitStatus, Sandbox

logger = logging.getLogger(__name__)


class Answer(Enum):
    NoAnswer = """
Observation: Your previous response was empty.
Please provide your Thought and a ```python code block.
"""
    NoCode = """
Observation: No Python code block detected.
Write some code within a ```python block to continue.
"""
    CodeCrash = """
Observation: Your python code is crashing.
Here is the stderr:\n
"""
    AssertCrash = """
The code executed was incorrect,
it crashes with the following assert:
                """
    AssertPassed = """
The code is working fine.
Now you must call the function `final_answer(final_code: str)`
with the code you produced.
Pass the code as a triple-quoted string to the function.
You must write
valid Python code in a ```python block ending with ``` and `<end_code>`.

Example:
```python
final_answer(\"\"\"def your_function():
    return True\"\"\")
"""


def init_timer(run: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(run)
    def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
        self.start_time = time.time()
        return run(self, *args, **kwargs)
    return wrapper


class MBPPAgent:

    def __init__(
            self,
            client: LLMClient,
            extractor: Extractor,
            sandbox: Sandbox,
            output_file: str
            ) -> None:
        self.client: LLMClient = client
        self.extractor: Extractor = extractor
        self.sandbox: Sandbox = sandbox
        self.output_file: str = output_file

        self.start_time: float = 0
        self.max_iteration: int = 10
        self.llm_no_answer = self._create_message(Answer.NoAnswer)
        self.llm_no_code = self._create_message(Answer.NoCode)
        self.llm_code_crash = self._create_message(Answer.CodeCrash)
        self.llm_assert_crash = self._create_message(Answer.AssertCrash)

    @staticmethod
    def _create_message(answer: Answer) -> Message:
        return Message(role=Role.USER, content=answer.value)

    @init_timer
    def run(self, task: MBPPTaskInput) -> SolutionOutput:

        messages: list[Message] = self.get_message(task)

        for _ in range(self.max_iteration):
            llm_answer = self.handle_api_response(messages)
            if llm_answer is None or llm_answer.content is None:
                messages.append(self.llm_no_answer)
                continue

            code = self.get_code(llm_answer.content)
            if isinstance(code, Message):
                messages.append(code)
                continue

            stdout, stderr, output_status = self.sandbox.execute(code)
            if output_status is ExitStatus.CRASH:
                self.custom_append(messages, stderr, stdout)
                continue

            result_asserts = self.sandbox.run_asserts(task.test_list)
            if self.assert_check(result_asserts, messages) is False:
                continue

            print("Sandbox finished ?", self.sandbox.finished)
            if self.sandbox.finished is False:
                print("==========")
                print("Telling llm to call final_answer")
                print("==========")
                messages.append(
                    Message(
                        role=Role.USER,
                        content=Answer.AssertPassed.value
                    )
                )
                continue

            elif self.sandbox.finished:
                print("==========")
                print("Returning with Sucess")
                print("==========")
                return self._generate_solution(
                    task,
                    self.client.steps,
                    self.sandbox.final_code,
                    "",
                    True
                )

        return self._generate_solution(task, self.client.steps)
        # to see how to handle properly the Error var each time
        # passing "" by default for now

    def assert_check(
            self,
            result_asserts: list[AssertOutput],
            messages: list[Message]
    ) -> bool:
        count_valid = 0
        for asserts in result_asserts:
            print("Status assert", asserts.status)
            print("STDERR assert", asserts.stderr)
            if asserts.status != ExitStatus.VALID:
                self.assert_message(
                    messages,
                    asserts.code_check,
                    asserts.stderr
                )
            else:
                count_valid += 1
        return count_valid == len(result_asserts)

    @staticmethod
    def _system_prompt() -> str:
        return (
            '''You are a Python agent solving MBPP tasks.

Write executable Python code in a ```python block ending with
``` and `<end_code>`. NO comments, NO docstrings and NO explanations.

Your code runs in a sandbox. You receive stdout and stderr.

If tests fail, fix the code and retry.

Every response must contain a Python code block followed by `<end_code>`.
'''
        )

    def get_message(self, task: MBPPTaskInput) -> list[Message]:
        content = task.task_definition + '\n' + task.function_definition
        system = Message(role=Role.SYSTEM, content=self._system_prompt())
        user = Message(role=Role.USER, content=content)
        return [system, user]

    def handle_api_response(self,  messages: list[Message]) -> Message | None:
        try:
            api_response = self.client.call_llm(messages)
        except LLMClientError as e:
            raise LLMClientError(f"LLM execution failed: {e}")
        return api_response

    def get_code(self, answer: str) -> str | Message:
        print("LLm Answer:", answer)
        code = self.extractor.extract_code(answer)
        print("LLm CODE:", code)
        if code is None:
            return self.llm_no_code
        return code

    def custom_append(
            self,
            messages: list[Message],
            stderr: str,
            stdout: str
    ) -> None:
        temp_mess = self.llm_code_crash.model_copy()
        if temp_mess.content is not None:
            temp_mess.content += stderr
            temp_mess.content += f"""
Here is the stdout:
{stdout}
"""
        messages.append(temp_mess)

    def assert_message(
            self,
            messages: list[Message],
            code_check: str,
            stderr: str
    ) -> None:
        output_txt = f"""\n
The code you runned:
{code_check}
Here is the traceback:
{stderr}
"""
        temp_mess = self.llm_assert_crash.model_copy()
        if temp_mess.content is not None:
            temp_mess.content += output_txt
        messages.append(temp_mess)

    def get_message(self, task: MBPPTaskInput) -> list[Message]:
        content = task.task_definition + '\n' + task.function_definition
        system = Message(role=Role.SYSTEM, content=self._system_prompt())
        user = Message(role=Role.USER, content=content)
        return [system, user]

    def handle_api_response(self,  messages: list[Message]) -> Message | None:
        try:
            api_response = self.client.call_llm(messages)
        except LLMClientError as e:
            raise LLMClientError(f"LLM execution failed: {e}")
        return api_response

    def get_code(self, answer: str) -> str | Message:
        print("LLm Answer:", answer)
        code = self.extractor.extract_code(answer)
        print("LLm CODE:", code)
        if code is None:
            return self.llm_no_code
        return code

    def custom_append(
            self,
            messages: list[Message],
            stderr: str,
            stdout: str
    ) -> None:
        temp_mess = self.llm_code_crash.model_copy()
        if temp_mess.content is not None:
            temp_mess.content += stderr
            temp_mess.content += f"""
Here is the stdout:
{stdout}
"""
        messages.append(temp_mess)

    def assert_message(
            self,
            messages: list[Message],
            code_check: str,
            stderr: str
    ) -> None:
        output_txt = f"""\n
The code you runned:
{code_check}
Here is the traceback:
{stderr}
"""
        temp_mess = self.llm_assert_crash.model_copy()
        if temp_mess.content is not None:
            temp_mess.content += output_txt
        messages.append(temp_mess)

    def _generate_solution(
            self,
            task: MBPPTaskInput,
            steps: list[StepMetrics],
            solution: str = "",
            error: str = "",
            sucess: bool = False
            ) -> SolutionOutput:

        output = SolutionOutput(
            task_id=str(task.task_id),
            benchmark="mbpp",
            success=sucess,
            solution=solution,
            iterations=max([s.step for s in steps]),
            total_requests=self.client.total_requests,
            total_input_tokens=sum([s.input_tokens for s in steps]),
            total_output_tokens=sum([s.output_tokens for s in steps]),
            total_time_seconds=time.time() - self.start_time,
            steps=steps,
            system_prompt=self._system_prompt(),
            error=error
        )
        return output
