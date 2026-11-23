from pathlib import Path
from pydantic import ValidationError
from agent_common.errors import ParsingError
from agent_common.models import AgentConfig


def load_global_config(file: str, model_cls: type[AgentConfig]) -> AgentConfig:

    config_file = Path(file)

    try:
        content = config_file.read_text(encoding="utf-8")
        return model_cls.model_validate_json(content)

    except OSError as e:
        raise ParsingError(f"Cannot read config file {file}: {e}")
    except ValidationError as e:
        errors = ", ".join(
            f"{err['loc']}: {err['msg']}" for err in e.errors())
        raise ParsingError(f"Invalid config file {file}: {errors}")
