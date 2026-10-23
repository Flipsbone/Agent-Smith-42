import logging
from .llm_client import LLMClient
from ..extractor.extractor import Extractor
# from sandbox import Sandbox

logger = logging.getLogger(__name__)


class Agent:

    def __init__(self) -> None:
        self.max_iteration = 5
        self.client = LLMClient()
        self.extractor = Extractor()
        # self.sandbox = Sandbox()

    def run(self, task: str) -> str | None:
        content = self.client.call_llm(task)

        if not content:
            "observation: no python block code has been detected in last call."

        code = self.extractor.extract_code(content)
        print(code)

        # is_finished, output_code = self.sandbox.execute(code)
        # print(is_finished, output_code)

        # for tun in range(1, self.max_iteration + 1):
        # response = self.client.call_llm(self.prompt_question, task)
        # if not response:
        # continue
        # print(f"IA :\n{response}")
        # code = self.extractor.extract_code(response)
        # print(code)
        # if not code:
        # observation_msg = "Observation: No Python code block detected. " \
        # "Write some code within a ```python block to continue."
        # self.messages.append({"role": "user", "content": observation_msg})
        # continue
        # self.messages.append({"role": "user", "content": response})
        # is_finished, output_code = sandbox.execute(code)
        # if is_finished:
        # return output_code
        # observation_msg = f"Observation:\n{output_code}"
        # self.messages.append({"role": "user", "content": observation_msg})

        return None


if __name__ == "__main__":
    task = "Calculate 5 + 5, then add 5 to the result, and call " \
        "final_answer() when you are finished."
    agent = Agent()
    agent.run(task)
