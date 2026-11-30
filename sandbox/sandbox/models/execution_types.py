from dataclasses import dataclass
from enum import Enum


class TransportType(Enum):
    STDIO = "stdio"
    HTTP = "http"


@dataclass
class TransportData:
    type: TransportType
    data: str
    env: dict[str, str] | None = None


@dataclass
class ExecutionResult:
    stdout: str
    stderr: str
    solution: str
