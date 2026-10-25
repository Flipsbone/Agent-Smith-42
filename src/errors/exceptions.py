class AgentError(Exception):
    """Application base exception."""


class LLMClientError(AgentError):
    """Raised during a data read or validation error."""
