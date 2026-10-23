import logging
from ..extractor.extractor import Extractor
from .llm_client import LLMClient, Message, Role
from ..sandbox.sandbox import Sandbox

logger = logging.getLogger(__name__)


class Agent:

    def __init__(self) -> None:
        self.max_iteration: int = 1

    def set_client(self, client: LLMClient) -> None:
        self._client: LLMClient = client

    def set_extractor(self, extractor: Extractor) -> None:
        self._extractor: Extractor = extractor

    def set_sandbox(self, sandbox: Sandbox) -> None:
        self._sandbox: Sandbox = sandbox

    @staticmethod
    def _build_prompt() -> str:
        system_instruction = "You are an agent that solves problems " \
            "by writing Python function. " \
            "At each step, briefly explain your reasoning (Thought), " \
            "then write your function in a Markdown block ```python ... ```" \
            "followed by <end_code>." \
            "Your code will be executed, and you will see the output of" \
            "any print() statements in the next turn." \
            "Variables persist in memory from one turn to the next." \
            "Once you have found the final answer, call the function" \
            "final_answer(your_function) within your Python code to finish."
        return system_instruction

    def run(self, task: str) -> str | None:
        system = Message(role=Role.SYSTEM, content=self._build_prompt())
        user = Message(role=Role.USER, content=task)
        messages: list[Message] = [system, user]

        for _ in range(1, self.max_iteration + 1):
            content = self._client.call_llm(messages)
            if not content:
                continue

            messages.append(Message(role=Role.ASSISTANT, content=content))

            code = self._extractor.extract_code(content)
            # print(f"Code extract :\n{code}")
            if not code:
                obs_msg: str = (
                    "Observation: No Python code block detected. "
                    "Write some code within a ```python block to continue."
                )
                messages.append(Message(role=Role.USER, content=obs_msg))
                continue

            stdout = self._sandbox.execute(code)
            print(stdout)
            # is_finished, output_code = self._sandbox.execute(code)
            # print(is_finished, output_code)
            # if is_finished:
            #     return str(output_code)
            # observation_msg = f"Observation:\n{output_code}"

        return None


if __name__ == "__main__":
    task = "Calculate 5 + 5, then add 5 to the result, and call " \
        "final_answer() when you are finished."
    agent = Agent()
    agent.run(task)
