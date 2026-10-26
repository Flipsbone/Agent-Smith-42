class AgentError(Exception):
    """Application base exception."""


class LLMClientError(AgentError):
    """Raised when the LLM client cannot complete a request."""
