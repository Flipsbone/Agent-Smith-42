
class SandboxError(BaseException):
    """Application base exception."""


class SandboxConfigError(SandboxError):
    """Raised when the config as face a problem."""


class SandboxTimeoutError(SandboxError):
    """Raised when a timeout occurs in sandbox."""
