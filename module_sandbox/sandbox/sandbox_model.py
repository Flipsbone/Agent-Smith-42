from dataclasses import dataclass

from sandbox.enums import ExitStatus


@dataclass
class ExecutionResult:
    stdout: str
    stderr: str
    status: ExitStatus
