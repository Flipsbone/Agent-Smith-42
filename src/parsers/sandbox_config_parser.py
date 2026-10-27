import json
import logging

from src.models.sandbox_config import SandboxConfig

logger = logging.getLogger(__name__)


def load_sandbox_config(file_path: str) -> SandboxConfig:
    try:
        if file_path:
            with open(file_path, 'r') as file:
                config_dict = json.load(file)
            return SandboxConfig.model_validate(config_dict)
    except Exception as e:
        logger.warning("File error occurred: %s", e)
    return SandboxConfig()
