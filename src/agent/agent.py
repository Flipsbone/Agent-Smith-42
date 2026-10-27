import logging

from src.parsers.sandbox_config_parser import load_sandbox_config_from_json

from ..errors import LLMClientError
from ..extractor.extractor import Extractor
from ..models import Message, Role
from ..sandbox.sandbox import OutputStatus, Sandbox
from .llm_client import LLMClient

logger = logging.getLogger(__name__)


class Agent:

    def __init__(
            self,
            client: LLMClient,
            extractor: Extractor,
            sandbox: Sandbox
            ) -> None:
        self._client: LLMClient = client
        self._extractor: Extractor = extractor
        self._sandbox: Sandbox = sandbox
        self.max_iteration: int = 5

    @staticmethod
    def _build_prompt() -> str:
        return (
            "You solve MBPP Python programming problems.\n"
            "Briefly explain your approach with Thought:, then write "
            "a Python function in a ```python ... ``` block, followed "
            "by <end_code>.\n"
            "when code is valid just call `final_answer(answer)`."
            "`final_answer(answer)` is already defined as a built-in in"
            "your environment"
        )

    def run(self, task: str) -> str | None:
        system = Message(role=Role.SYSTEM, content=self._build_prompt())
        user = Message(role=Role.USER, content=task)
        messages: list[Message] = [system, user]

        for _ in range(self.max_iteration):
            try:
                api_response = self._client.call_llm(messages)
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

            code = self._extractor.extract_code(api_response)
            if not code:
                obs_msg = (
                    "Observation: No Python code block detected. "
                    "Write some code within a ```python block to continue."
                )
                messages.append(Message(role=Role.USER, content=obs_msg))
                continue

            logger.info("Extract code :\n%s", code)
            stdout, stderr, output_status = (
                self._sandbox.execute(code))
            logger.info("STDOUT: %s STDERR: %s", stdout, stderr)

            if output_status == OutputStatus.FINISHED:
                logger.info("Finished: %s", output_status)
                return code

            output = stdout + stderr
            if not output:
                output = "Code executed successfully with no output." \
                    "Use print() to see results or final_answer() to finish."

            observation_msg = f"Observation:\n{output}"
            messages.append(Message(role=Role.USER, content=observation_msg))

        return None


if __name__ == "__main__":
    task = "Calculate 5 + 5, then add 5 to the result, and call " \
        "final_answer() when you are finished."
    sandbox_cfg = load_sandbox_config_from_json("configs/sandbox_config.json")
    agent = Agent(LLMClient(), Extractor(), Sandbox(sandbox_cfg))
    agent.run(task)
