import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Generic

from agent_common.client_protocol import Client
from agent_common.enums import Status
from agent_common.errors import AgentError
from agent_common.extractor import Extractor
from agent_common.models import AgentMsg, Message, SolutionOutput, TaskInputT
from sandbox import Sandbox


class Agent(ABC, Generic[TaskInputT]):
    # Dependencies
    client: Client
    extractor: Extractor
    sandbox: Sandbox

    # Configuration
    output_file: str
    max_iterations: int

    # Runtime state
    task: TaskInputT
    stdout: str
    stderr: str
    start_time: float
    history: list[Message]
    status: Status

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
        self.max_iterations = 10
        self.start_time = 0
        self.history = []
        self.status = Status.NEW_LOOP

    @abstractmethod
    def initialize(self, task: TaskInputT) -> None: ...

    @abstractmethod
    def thought(self) -> None: ...

    @abstractmethod
    def extracting(self) -> None: ...

    @abstractmethod
    def acting(self) -> None: ...

    @abstractmethod
    def observation(self) -> None: ...

    def generate_solution(self) -> None:
        solution = SolutionOutput(
            task_id=str(self.task.task_id),
            benchmark="mbpp",
            success=success,
            solution=solution_code,
            iterations=len(self.client.steps),
            total_requests=self.client.total_requests,
            total_input_tokens=sum(
                step.input_tokens for step in self.client.steps
            ),
            total_output_tokens=sum(
                step.output_tokens for step in self.client.steps
            ),
            total_time_seconds=round(time.time() - self.start_time, 2),
            steps=self.client.steps,
            system_prompt=Prompt.SYSTEM_PROMPT.value,
            error=error or self.last_error or None,
        )
        self.save_solution(solution)
        return solution
    
    def save_solution(self, solution: SolutionOutput) -> None:
        try:
            target_file = Path(self.output_file)
            cache_dir = target_file.parent
            cache_dir.mkdir(parents=True, exist_ok=True)
            with open(target_file, "w", encoding="utf-8") as f:
                f.write(solution.model_dump_json(indent=4))
        except (OSError, PermissionError) as error:
            msg = AgentMsg.CONFIG_FAILURE.value.format(error=error)
            raise AgentError(msg)

    def set_status(self, status: Status) -> None:
        if self.status == Status.NEW_LOOP or status == Status.NEW_LOOP:
            self.status = status

    def run(self, task: TaskInputT) -> SolutionOutput:
        self.start_time = time.time()
        self.task = task
        self.initialize(task)

        for _ in range(self.max_iterations):
            self.set_status(Status.NEW_LOOP)

            self.thought()

            self.extracting()

            self.acting()

            self.observation()

            if self.sandbox.finished:
                return self.generate_solution(success=True)

        self.generate_solution()

        return self.generate_solution(
            success=False,
            error=AgentMsg.MAX_ITERATIONS.value,
        )
