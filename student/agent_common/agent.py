import time
from abc import ABC, abstractmethod
from typing import Generic, TypeVar
from agent_common.client_protocol import Client
from agent_common.extractor import Extractor
from agent_common.models import (
    MBPPTaskInput,
    SolutionOutput,
    Status,
    SWEBenchTaskInput,
)
from sandbox import Sandbox
from agent_common.models import CommonMsg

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
        self.history: list = []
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

    @abstractmethod
    def _save_solution(self, solution: SolutionOutput) -> None: ...

    @abstractmethod
    def set_status(self, status: Status) -> None: ...

    def run(self, task: TaskT) -> SolutionOutput:
        self.start_time = time.time()
        self.task = task
        self.initialize(task)

        for _ in range(self.max_iterations):
            self.status = Status.NEW_LOOP

            self.thought()

            if self.status == Status.NEW_LOOP:
                self.extracting()

            if self.status == Status.NEW_LOOP:
                self.acting()

            self.observation()

            if self.sandbox.finished:
                return self.generate_solution(success=True)

        return self.generate_solution(
            success=False,
            error=CommonMsg.MAX_ITERATIONS.value,
        )
