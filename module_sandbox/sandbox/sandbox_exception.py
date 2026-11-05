
class AgentError(Exception):
    """Application base exception."""

class SandboxConfigError(AgentError):
    """Raised when the config as face a problem."""

