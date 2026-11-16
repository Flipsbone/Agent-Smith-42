from abc import ABC, abstractmethod
from pathlib import Path

from agent_common.client_protocol import Client
from agent_common.enums import Status
from agent_common.errors import AgentError
from agent_common.extractor import Extractor
from agent_common.models import SolutionOutput, TaskInput
from sandbox import Sandbox


class Agent(ABC):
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

    def _save_solution(self, solution: SolutionOutput) -> None:
        try:
            target_file = Path(self.output_file)
            cache_dir = target_file.parent
            cache_dir.mkdir(parents=True, exist_ok=True)

            with open(target_file, "w", encoding="utf-8") as f:
                f.write(solution.model_dump_json(indent=4))

        except (OSError, PermissionError) as error:
            raise AgentError(f"Configuration failure: {error}")

    @abstractmethod
    def generate_solution(self, success: bool, error: str = "") -> None: ...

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
    def run(self, task: TaskInput) -> None: ...
