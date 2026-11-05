from dataclasses import dataclass
from src.enums import ExitStatus


@dataclass
class ExecutionResult:
    stdout: str
    stderr: str
    status: ExitStatus
