
class AgentError(BaseException):
    """Application base exception."""


class SandboxConfigError(AgentError):
    """Raised when the config as face a problem."""


class SandboxTimeoutError(AgentError):
    """Raised when a timeout occurs in sandbox."""
