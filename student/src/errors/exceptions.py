class AgentError(Exception):
    """Application base exception."""


class LLMClientError(AgentError):
    """Raised when the LLM client cannot complete a request."""


class ParsingError(AgentError):
    """Raised when a input file can't be parsed."""


class SandboxConfigError(AgentError):
    """Raised when the config as face a problem."""


class MbppAgentError(AgentError):
    """Raised when the config as face a problem."""
