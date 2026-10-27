import json

from pydantic import parse_obj_as

from src.models.sandbox_config import SandboxConfig


def load_sandbox_config_from_json(file_path: str) -> SandboxConfig:
    try:
        with open(file_path, 'r') as file:
            config_dict = json.load(file)
        return parse_obj_as(SandboxConfig, config_dict)
    except Exception as e:
        print(f"An error occured {e}")
        return parse_obj_as(SandboxConfig, {})
