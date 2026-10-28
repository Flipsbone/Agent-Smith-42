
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
from src.sandbox.sandbox import ExitStatus, Sandbox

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
        self.max_iteration: int = 3
        self.llm_no_answer: Message = Message(
            role=Role.USER,
            content=Answer.NoAnswer.value
        )
        self.llm_no_code = Message(
            role=Role.USER,
            content=Answer.NoCode.value
        )
        self.llm_code_crash = Message(
            role=Role.USER,
            content=Answer.CodeCrash.value
        )

    @staticmethod
    def _system_prompt() -> str:
        return (
            '''You are a Python agent solving MBPP tasks.

Write executable Python code in a ```python block ending with
``` and `<end_code>`. NO comments, NO docstrings and NO explanations.

Your code runs in a sandbox. You receive stdout and stderr.

If tests fail, fix the code and retry.

Once the solution is verified, call `final_answer(code)` with the
complete Python function source as a string.

Every response must contain a Python code block followed by `<end_code>`.

Example:

Step 1 - Generate the function:
```python
def add(a: int, b: int) -> int:
    return a + b```<end_code>

Step 2 - Submit the final solution:
```python
final_answer("""
def add(a: int, b: int) -> int:
    return a + b
""")```<end_code>
'''
        )

    def _generate_solution(
            self,
            task: MBPPTaskInput,
            steps: list[StepMetrics],
            solution: str,
            error: str
            ) -> SolutionOutput:

        output = SolutionOutput(
            task_id=str(task.task_id),
            benchmark="mbpp",
            success=(solution != ""),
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

    def get_message(self, task: MBPPTaskInput) -> list[Message]:
        content = task.task_definition + '\n' + task.function_definition
        system = Message(role=Role.SYSTEM, content=self._system_prompt())
        user = Message(role=Role.USER, content=content)
        return [system, user]

    def handle_api_response(self,  messages: list[Message]) -> Message:
        try:
            api_response = self.client.call_llm(messages)
        except LLMClientError as e:
            raise LLMClientError(f"LLM execution failed: {e}")
        if api_response is None:
            return self.llm_no_answer
        return api_response

    def get_code(self, answer: str) -> str | Message:
        code = self.extractor.extract_code(answer)
        if code is None:
            return self.llm_no_code
        return code

    def custom_append(self, messages: list[Message], stderr: str) -> None:
        temp_mess = self.llm_code_crash.model_copy()
        temp_mess.content += stderr
        messages.append(temp_mess)

    @init_timer
    def run(self, task: MBPPTaskInput) -> SolutionOutput:

        messages: list[Message] = self.get_message(task)

        for _ in range(self.max_iteration):
            llm_answer = self.handle_api_response(messages)
            if llm_answer.content is self.llm_no_answer:
                messages.append(llm_answer)
                continue

            code = self.get_code(llm_answer.content)
            if isinstance(code, Message):
                messages.append(code)
                continue

            print(f"Code: {code}")
            stdout, stderr, output_status = self.sandbox.execute(code)
            print(
                f"\n========\nOutputStatus runned: {output_status}\n=======\n"
            )
            if output_status is ExitStatus.CRASH:
                self.custom_append(messages, stderr)
                continue

            result_asserts = self.sandbox.run_asserts(task.test_list)
            for each_assert in result_asserts:
                print(f"Assert status: {each_assert.status}")
                if each_assert.status != ExitStatus.VALID:
                    new_prompt = f"""
                    The code executed was incorrect,
                    it crashes with the following assert:
                    \n
                    {each_assert.code_check}
                    \n
                    Here is the traceback:
                    {each_assert.stderr}
                    """
                    messages.append(
                        Message(
                            role=Role.USER,
                            content=new_prompt
                        )
                    )
                    continue
                # to the same system as before

            if output_status == ExitStatus.FINISHED:
                return self._generate_solution(
                    task, self.client.steps, self.sandbox.final_value, "")

            output = stdout + stderr  # differencier stdout et stderr pour
            # le llm, ex: stdout: "all the stdout, stderr: "all the stderr"
            if not output:
                output = ("Code executed successfully with no output."
                          "Use final_answer() to finish.")

            obs_msg = f"Observation:\n{output}"
            messages.append(Message(role=Role.USER, content=obs_msg))

# to do this part out of the for i in max iter
        return self._generate_solution(task, self.client.steps, "", "")
        # add stderr output if error of max iteration
