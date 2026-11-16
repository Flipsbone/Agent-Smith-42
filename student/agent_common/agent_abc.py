from abc import ABC, abstractmethod

from agent_common.client_protocol import Client
from agent_common.extractor import Extractor
from agent_common.models import (
    MBPPTaskInput,
    SolutionOutput,
    Status,
    SWEBenchTaskInput,
)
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

    @abstractmethod
    def _save_solution(self, solution: SolutionOutput) -> None: ...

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
    def run(self, task: SWEBenchTaskInput | MBPPTaskInput) -> None: ...
