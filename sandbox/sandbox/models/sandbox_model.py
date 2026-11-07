from dataclasses import dataclass

from sandbox.models.execution_types import ExitStatus


@dataclass
class ExecutionResult:
    stdout: str
    stderr: str
    status: ExitStatus
