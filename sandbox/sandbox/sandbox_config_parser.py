import logging
from pathlib import Path

from pydantic import ValidationError

from sandbox.errors.exceptions import SandboxConfigError
from sandbox.models.sandbox_config import EnvironmentConfig

logger = logging.getLogger(__name__)


class SandboxConfigManager:

    def __init__(self, file_path: str) -> None:
        self.path = Path(file_path)
        self.config_dir = self.path.parent

    def get_config(self) -> EnvironmentConfig:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)

            if not self.path.exists():
                self.path.write_text(
                    EnvironmentConfig().model_dump_json(indent=4),
                    encoding="utf-8",
                )
                logger.info(f"Created configuration file {self.path}")
                return EnvironmentConfig()
            with open(self.path, "r", encoding="utf-8") as file_sandbox_config:
                return EnvironmentConfig.model_validate_json(
                    file_sandbox_config.read())

        except (OSError, PermissionError) as error:
            raise SandboxConfigError(f"Configuration failure: {error}")
        except ValidationError:
            logger.error("Clamp with default EnvironmentConfig")
            return EnvironmentConfig()
