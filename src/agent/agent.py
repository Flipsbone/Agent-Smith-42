import logging
from .llm_client import LLMClient
from ..extractor.extractor import Extractor
# from sandbox import Sandbox

logger = logging.getLogger(__name__)


class Agent:

    def __init__(self) -> None:
        self.max_iteration: int = 1
        self.client = LLMClient()
        self.extractor = Extractor()
        # self.sandbox = Sandbox()

    @staticmethod
    def _build_prompt() -> str:
        system_instruction = "You are an agent that solves problems " \
            "by writing Python code. " \
            "At each step, briefly explain your reasoning (Thought), " \
            "then write your code in a Markdown block ```python ... ```" \
            "followed by <end_code>." \
            "Your code will be executed, and you will see the output of" \
            "any print() statements in the next turn." \
            "Variables persist in memory from one turn to the next." \
            "Once you have found the final answer, call the function" \
            "final_answer(your_answer) within your Python code to finish."
        return system_instruction

    def run(self, task: str) -> str | None:
        self.client.set_system_prompt(self._build_prompt())
        for turn in range(1, self.max_iteration + 1):
            content = self.client.call_llm(task)
            if not content:
                continue
            code = self.extractor.extract_code(content)
            print(f"Code extract :\n{code}")
            if not code:
                observation_msg: str = (
                    "Observation: No Python code block detected. "
                    "Write some code within a ```python block to continue."
                )
                task = observation_msg
                continue
            # is_finished, output_code = self.sandbox.execute(code)
            # print(is_finished, output_code)
            # if is_finished:
            #     return str(output_code)
            # observation_msg = f"Observation:\n{output_code}"
            # self.messages.append({"role": "user", "content": observation_msg})

        return None


if __name__ == "__main__":
    task = "Calculate 5 + 5, then add 5 to the result, and call " \
        "final_answer() when you are finished."
    agent = Agent()
    agent.run(task)
