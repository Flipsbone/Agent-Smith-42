from dataclasses import dataclass
from enum import Enum, auto


class ExitStatus(Enum):
    VALID = auto()
    CRASH = auto()
    FINISHED = auto()


class TransportType(Enum):
    STDIO = "stdio"
    HTTP = "http"


@dataclass
class TransportData:
    type: TransportType
    data: str


@dataclass
class ExecutionResult:
    stdout: str
    stderr: str
    status: ExitStatus
