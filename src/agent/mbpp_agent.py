import logging

from src.parsers.sandbox_config_parser import load_sandbox_config_from_json

from ..errors import LLMClientError
from ..extractor.extractor import Extractor
from ..models import MBPPTaskInput, Message, Role
from ..sandbox.sandbox import ExitStatus, Sandbox
from .llm_client import LLMClient

logger = logging.getLogger(__name__)


class MBPPAgent:

    def __init__(
            self,
            client: LLMClient,
            extractor: Extractor,
            sandbox: Sandbox
            ) -> None:
        self.client: LLMClient = client
        self.extractor: Extractor = extractor
        self.sandbox: Sandbox = sandbox
        self.max_iteration: int = 3

    @staticmethod
    def _build_prompt() -> str:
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

    def run(self, task: MBPPTaskInput) -> str | None:
        content = task.task_definition + '\n' + task.function_definition

        logger.info("new mbpp task: %s", content)

        system = Message(role=Role.SYSTEM, content=self._build_prompt())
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
                return self.sandbox.final_value

            output = stdout + stderr  # differencier stdout et stderr pour
            # le llm, ex: stdout: "all the stdout, stderr: "all the stderr"
            if not output:
                output = ("Code executed successfully with no output."
                          "Use final_answer() to finish.")

            obs_msg = f"Observation:\n{output}"
            messages.append(Message(role=Role.USER, content=obs_msg))

        return None


if __name__ == "__main__":
    task = MBPPTaskInput(
        task_id=0,
        task_definition="Calculate 5 + 5, then add 5 to the result.",
        function_definition="Return the final value with final_answer().",
    )
    sandbox_cfg = load_sandbox_config_from_json("configs/sandbox_config.json")
    agent = MBPPAgent(LLMClient(), Extractor(), Sandbox(sandbox_cfg))
    agent.run(task)
