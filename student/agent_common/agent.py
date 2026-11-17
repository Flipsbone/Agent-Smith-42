import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Generic, TypeVar
from agent_common.client_protocol import Client
from agent_common.errors import AgentError
from agent_common.extractor import Extractor
from agent_common.models import AgentMsg, SolutionOutput, Status
from agent_common.models import Message
from sandbox import Sandbox

TaskT = TypeVar("TaskT")  # exist in python 3.12 better way to do the same


class Agent(ABC, Generic[TaskT]):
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
        self.output_file = output_file
        self.max_iterations: int = 10
        self.start_time: float = 0
        self.history: list[Message] = []
        self.status: Status = Status.NEW_LOOP
        self.task: TaskT | None = None

    @abstractmethod
    def initialize(self, task: TaskT) -> None: ...

    @abstractmethod
    def thought(self) -> None: ...

    @abstractmethod
    def extracting(self) -> None: ...

    @abstractmethod
    def acting(self) -> None: ...

    @abstractmethod
    def observation(self) -> None: ...

    @abstractmethod
    def generate_solution(
        self, success: bool, error: str = "") -> SolutionOutput: ...

    def set_status(self, status: Status) -> None:
        if self.status == Status.NEW_LOOP or status == Status.NEW_LOOP:
            self.status == status

    def run(self, task: TaskT) -> SolutionOutput:
        self.start_time = time.time()
        self.task = task
        self.initialize(task)

        for _ in range(self.max_iterations):

            self.set_status(Status.NEW_LOOP)

            self.thought()

            self.extracting()

            self.acting()

            if self.sandbox.finished:
                return self.generate_solution(success=True)

            self.observation()

        return self.generate_solution(
            success=False,
            error=AgentMsg.MAX_ITERATIONS.value,
        )

    def save_solution(self, solution: SolutionOutput) -> None:
        try:
            target_file = Path(self.output_file)
            cache_dir = target_file.parent
            cache_dir.mkdir(parents=True, exist_ok=True)
            with open(target_file, 'w', encoding='utf-8') as f:
                f.write(solution.model_dump_json(indent=4))
        except (OSError, PermissionError) as error:
            msg = AgentMsg.CONFIG_FAILURE.value.format(error=error)
            raise AgentError(msg)
