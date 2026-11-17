import argparse


class CLIParser:
    def __init__(self, description: str = "Launch Agent...") -> None:
        self.parser = argparse.ArgumentParser(description=description)
        self._setup_arguments()

    def _setup_arguments(self) -> None:
        self.parser.add_argument(
            "--task-file",
            required=True,
            help="path to task file"
        )
        self.parser.add_argument(
            "--output",
            required=True,
            help="path to output file"
        )
        self.parser.add_argument(
            "--model-name",
            help="model Name LLM",
            default="openrouter/free"
        )
        self.parser.add_argument(
            "--provider-url",
            help="URL API",
            default="https://openrouter.ai/api/v1/chat/completions"
        )

    def parse(self) -> argparse.Namespace:
        return self.parser.parse_args()
