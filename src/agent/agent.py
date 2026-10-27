import logging

from src.parsers.sandbox_config_parser import load_sandbox_config_from_json

from ..errors import LLMClientError
from ..extractor.extractor import Extractor
from ..models import MBPPTaskInput, Message, Role
from ..sandbox.sandbox import OutputStatus, Sandbox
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
            "You solve MBPP Python programming problems.\n"
            "Briefly explain your approach with Thought:, then write "
            "a Python function without comment or docstring,"
            " in a ```python ... ``` block, followed "
            "by <end_code>.\n"
            "when code is valid just call `final_answer(answer)`."
            "`final_answer(answer)` is already defined as a built-in in"
            "your environment"
        )

    def run(self, task: MBPPTaskInput) -> str | None:
        content = task.task_definition + task.function_definition

        system = Message(role=Role.SYSTEM, content=self._build_prompt())
        user = Message(role=Role.USER, content=content)
        messages: list[Message] = [system, user]

        for _ in range(self.max_iteration):
            try:
                api_response = self.client.call_llm(messages)
            except LLMClientError as e:
                logger.error(f"LLM execution failed: {e}")
                raise LLMClientError(f"LLM execution failed: {e}")

            if not api_response:
                obs_msg = (
                    "Observation: Your previous response was empty."
                    "Please provide your Thought and a ```python code block."
                )
                messages.append(Message(role=Role.USER, content=obs_msg))
                continue

            messages.append(Message(role=Role.ASSISTANT, content=api_response))

            code = self.extractor.extract_code(api_response)
            if not code:
                obs_msg = (
                    "Observation: No Python code block detected. "
                    "Write some code within a ```python block to continue."
                )
                messages.append(Message(role=Role.USER, content=obs_msg))
                continue

            logger.info("Extract code :\n%s", code)
            stdout, stderr, output_status = (
                self.sandbox.execute(code))
            logger.info("STDOUT: %s STDERR: %s", stdout, stderr)

            if output_status == OutputStatus.FINISHED:
                logger.info("Finished: %s", output_status)
                return code

            output = stdout + stderr  # differencier stdout et stderr pour
            # le llm, ex: stdout: "all the stdout, stderr: "all the stderr"
            if not output:
                output = "Code executed successfully with no output." \
                    "Use print() to see results or final_answer() to finish."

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
