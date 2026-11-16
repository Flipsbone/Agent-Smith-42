from abc import ABC, abstractmethod

from sandbox import Sandbox

from agent_common.extractor import Extractor
from agent_common.client import Client
from agent_common.models import Status


class Agent(ABC):
    def __init__(
        self,
        client: Client, extractor: Extractor, sandbox: Sandbox
    ) -> None:
        self.client = client
        self.extractor = extractor
        self.sandbox = sandbox

    def set_status(self, status: Status) -> None:

    def observation(self) -> None:

    def acting(self) -> None:

    def extracting(self) -> None:

    def thought(self) -> None: ...

    def run(self, task: SWEBenchTaskInput) -> None: ...