
import logging
import time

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

    def run(self, task: MBPPTaskInput) -> SolutionOutput:
        self.start_time = time.time()
        content = task.task_definition + '\n' + task.function_definition

        logger.info("new mbpp task: %s", content)

        system = Message(role=Role.SYSTEM, content=self._system_prompt())
        user = Message(role=Role.USER, content=content)
        messages: list[Message] = [system, user]

        for i in range(self.max_iteration):
            logger.info("llm call (%d/%d)", (i + 1), self.max_iteration)
            try:
                api_response = self.client.call_llm(messages)
            except LLMClientError as e:
                logger.error(f"LLM execution failed: {e}")
                raise LLMClientError(f"LLM execution failed: {e}")

            if api_response is None:
                obs_msg = (
                    "Observation: Your previous response was empty. "
                    "Please provide your Thought and a ```python code block."
                )
                logger.debug("api_response is None")
                logger.debug("adding obs_msg : %s", obs_msg)
                messages.append(Message(role=Role.USER, content=obs_msg))
                continue

            messages.append(api_response)

            code = self.extractor.extract_code(api_response.content)
            if not code:
                obs_msg = (
                    "Observation: No Python code block detected. "
                    "Write some code within a ```python block to continue."
                )
                logger.debug("No code extracted.")
                logger.debug("adding obs_msg : %s", obs_msg)
                messages.append(Message(role=Role.USER, content=obs_msg))
                continue

            logger.info("Extract code :\n%s", code)

            stdout, stderr, output_status = self.sandbox.execute(code)
            # print(f"out: {stdout}, err: {stderr}, status: {output_status}")
            result_asserts = self.sandbox.run_asserts(task.test_list)
            for each_assert in result_asserts:
                print(each_assert.status)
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
                    # add to the message all the required element
                    continue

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

        return self._generate_solution(task, self.client.steps, "", stderr)
