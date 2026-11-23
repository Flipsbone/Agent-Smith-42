import argparse

from agent_common.enums import ApiUrl, DefaultModel

DEFAULT_PROVIDER = ApiUrl.OPENROUTER.value
DEFAULT_MODEL = DefaultModel.OPENROUTER.value


def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Launch Agent...")

    parser.add_argument("--task-file", required=True, help="path to task file")
    parser.add_argument("--output", required=True, help="path to output file")
    parser.add_argument("--model-name", default=DEFAULT_MODEL)
    parser.add_argument("--provider-url", default=DEFAULT_PROVIDER)

    return parser.parse_args(argv)
