import logging
from pathlib import Path

from pydantic import ValidationError

from sandbox.errors.exceptions import SandboxConfigError
from sandbox.models.sandbox_config import EnvironmentConfig, SandboxConfig

logger = logging.getLogger(__name__)


class SandboxConfigManager:

    def __init__(self, file_path: str) -> None:
        self.path = Path(file_path)

    def get_config(self) -> EnvironmentConfig:
        try:
            if not self.path.exists():
                if self.path.name != "sandbox_template.json":
                    raise SandboxConfigError(
                        f"Configuration file '{self.path}' not found. "
                        "Expected 'sandbox_template.json' ")
                self.path.write_text(
                    SandboxConfig().model_dump_json(indent=4),
                    encoding="utf-8",
                )
                logger.info(f"Created configuration file {self.path}")
                return EnvironmentConfig()
            with open(self.path, "r", encoding="utf-8") as file_sandbox_config:
                sandbox_config = SandboxConfig.model_validate_json(
                    file_sandbox_config.read()
                )
                return EnvironmentConfig(sandbox_config=sandbox_config)

        except OSError as error:
            raise SandboxConfigError(f"Configuration failure: {error}")
        except ValidationError:
            logger.error("Clamp with default EnvironmentConfig")
            return EnvironmentConfig()
