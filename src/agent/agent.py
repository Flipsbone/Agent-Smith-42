import logging
from ..extractor.extractor import Extractor
from .llm_client import LLMClient, Message, Role
from ..sandbox.sandbox import Sandbox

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
        self.max_iteration: int = 1

    @staticmethod
    def _build_prompt() -> str:
        return (
            "You solve MBPP Python programming problems.\n"
            "Briefly explain your approach with Thought:, then write "
            "a Python function in a ```python ... ``` block, followed "
            "by <end_code>.\n"
            "when code is valid call final_answer(your_solution_code):"
            "pass your Python code as the argument"
        )

    def run(self, task: str) -> str | None:
        system = Message(role=Role.SYSTEM, content=self._build_prompt())
        user = Message(role=Role.USER, content=task)
        messages: list[Message] = [system, user]

        for _ in range(self.max_iteration):
            content = self._client.call_llm(messages)
            if not content:
                obs_msg = (
                    "Observation: Your previous response was empty."
                    "Please provide your Thought and a ```python code block."
                )
                messages.append(Message(role=Role.USER, content=obs_msg))
                continue

            messages.append(Message(role=Role.ASSISTANT, content=content))

            code = self._extractor.extract_code(content)
            if not code:
                obs_msg = (
                    "Observation: No Python code block detected. "
                    "Write some code within a ```python block to continue."
                )
                messages.append(Message(role=Role.USER, content=obs_msg))
                continue


            # elif code.startswith("final_answer(```python") and code.endswith("```"):
                # print(code)
                # return

            print(code)
            stdout, stderr = self._sandbox.execute(code)
            print(stdout, stderr)
            # is_finished, output_code = self._sandbox.execute(code)
            # print(is_finished, output_code)
            # if is_finished:
            #     return str(output_code)
            # observation_msg = f"Observation:\n{output_code}"

        return None


if __name__ == "__main__":
    task = "Calculate 5 + 5, then add 5 to the result, and call " \
        "final_answer() when you are finished."
    agent = Agent(LLMClient(), Extractor(), Sandbox())
    agent.run(task)
