import argparse


def parse_arguments() -> argparse.Namespace:

    parser = argparse.ArgumentParser(description=" Lunch agent MBPP...")

    parser.add_argument(
        "--task-file",
        required=True,
        help="path to task file"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="path to output file"
    )
    parser.add_argument(
        "--model-name",
        help="model Name LLM",
        default="openrouter/free"
    )
    parser.add_argument(
        "--provider-url",
        help="URL API",
        default="https://openrouter.ai/api/v1/chat/completions"
    )

    return parser.parse_args()
