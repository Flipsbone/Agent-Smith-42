
from llm_client import LLMClient
from extractor import Extractor
# from sandbox import Sandbox


class Agent:

    def __init__(self, llm: str, task: str):
        self.max_iteration: int = 5
        self.messages: list[dict[str, str]] = []
        self.client = LLMClient()
        self.extractor = Extractor()
        # self.sandbox = Sandbox()
        self.task = task
        self.prompt_question = self._build_prompt_question()

    @staticmethod
    def _build_prompt_question() -> str:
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

    # @staticmethod
    # def _call_llm() -> any:
    #     import os
    #     import json
    #     import requests
    #     url = "https://openrouter.ai/api/v1/chat/completions"
    #     headers = {
    #         "Authorization": f"Bearer {os.environ.get('OPENROUTER_API_KEY')}"
    #         "Content-Type": "application/json",
    #     }
    #     payload = {
    #         "model": "openrouter/free",
    #         "messages": [{"role": "user", "content": "Hello"}],
    #         "temperature": 0,
    #         "max_tokens": 1000,
    #         "top_p": 0.1,
    #         "frequency_penalty": 0,
    #         "presence_penalty": 0,
    #     }
    #     response = requests.post(url, headers=headers, json=payload)
    #     return (str(response.json()))

    def run(self, task: str) -> str | None:
        messages = [
            {"role": "system", "content": self.prompt_question},
            {"role": "user", "content": self.task}
            ]

        for tun in range(1, self.max_iteration + 1):
            llm_response = self.client.call_llm()
            if not llm_response:
                continue
            print(f"IA :\n{llm_response}")
            self.messages.append({"role": "user", "content": llm_response})

            code = self.extractor.extract_code(llm_response)

            if not code:
                observation_msg = "Observation: No Python code block detected. " \
                    "Write some code within a ```python block to continue."
                self.messages.append({"role": "user", "content": observation_msg})
                continue

            is_finished, output_code = sandbox.execute(code)

            if is_finished:
                return output_code

            observation_msg = f"Observation:\n{output_code}"
            self.messages.append({"role": "user", "content": observation_msg})

        return None


if __name__ == "__main__":
    task = "Calculate 5 + 5, then add 5 to the result, and call " \
        "final_answer() when you are finished."
    agent = Agent("llm", task)
    agent.run(task)

