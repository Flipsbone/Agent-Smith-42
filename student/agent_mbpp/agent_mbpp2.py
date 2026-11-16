import logging
import time


from abc import ABC, abstractmethod

from agent_common.client_protocol import Client
from agent_common.extractor import Extractor
from agent_common.models import (
    MBPPTaskInput,
    SolutionOutput,
    Status,
)
from agent_mbpp.errors.exceptions import LLMClientError
from agent_mbpp.agent_messages import AgentMsg, Prompt
from agent_mbpp.models.llm_client_model import Message, Role
from sandbox import Sandbox

logger = logging.getLogger(__name__)


class MBPPAgent(ABC):
    def __init__(
        self,
        client: Client,
        extractor: Extractor,
        sandbox: Sandbox,
        output_file: str,
    ) -> None:
        self.client = client
        self.extractor = extractor
        self.sandbox = sandbox
        self.start_time: float = 0
        self.max_iteration: int = 10
        self.output_file = output_file
        self.status: Status = Status.NEW_LOOP
        self.last_code: str = ""
        self.last_error: str = ""
        self.validated_code: str = ""

    def _init_loop(self, task: MBPPTaskInput) -> None:
        self.start_time = time.time()
        tools_doc = self.sandbox.get_tools_documentation()
        self.messages = self._init_messages(task, tools_doc)

    @staticmethod
    def _init_messages(task: MBPPTaskInput, tools_doc: str) -> list[Message]:
        system_content = Prompt.SYSTEM_PROMPT.value.format(tool=tools_doc)
        task_content = Prompt.TASK.value.format(
            definition=task.task_definition,
            signature=task.function_definition,
            test=task.test_list[0],
        )
        return [
            Message(role=Role.SYSTEM, content=system_content),
            Message(role=Role.USER, content=task_content),
        ]

    @abstractmethod
    def _save_solution(self, solution: SolutionOutput) -> None: ...


    def generate_solution(self, success: bool, error: str = "") -> None:
        steps = self.client.steps
        self._save_solution(
            SolutionOutput(
                task_id=str(self.task.instance_id),
                benchmark="Mbppbench",
                success=success,
                solution=self.solution,
                iterations=len(steps),
                total_requests=self.client.total_requests,
                total_input_tokens=sum(step.input_tokens for step in steps),
                total_output_tokens=sum(step.output_tokens for step in steps),
                total_time_seconds=round(time.time() - self.start_time, 2),
                steps=self.client.steps,
                system_prompt=str(self.history[0].content),
                error=error or None,
            )
        )

    @abstractmethod
    def set_status(self, status: Status) -> None: ...

    @abstractmethod
    def observation(self) -> None: ...

    @abstractmethod
    def acting(self) -> None: ...

    @abstractmethod
    def extracting(self) -> None: ...

    @abstractmethod
    def thought(self) -> None: ...

    @abstractmethod
    def run(self, task: MBPPTaskInput) -> None:
        self._init_loop(task)

        for _ in range(self.max_iteration):

            try:
                self.thought()
            except LLMClientError as e:
                logger.error(f"Error LLM client : {e}")
                return self.generate_solution(False, error=str(e))

            self.extracting()

            self.acting()

            self.observation()

            if self.sandbox.finished:
                self.generate_solution(True)

        self.generate_solution(
            error="Max iterations reached without calling final_answer.",
            success=False,
        )
