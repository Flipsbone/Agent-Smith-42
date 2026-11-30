import argparse
import questionary


OPENROUTER = "https://openrouter.ai/api/v1"
GOOGLE = "https://generativelanguage.googleapis.com/v1beta/openai"


MODELS_BY_PROVIDER = {
    OPENROUTER: [
        "nvidia/nemotron-3-ultra-550b-a55b:free",
        "baidu/ernie-5.5-flash-preview:free",
        "nvidia/nemotron-3.5-super-vl:free",
        "particle-ai/particle-1:free",
        "nvidia/nemotron-3.5-lightning:free",
        "recursive/flint-v1.0:free",
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
        "liquid/lfm-3-1.7b:free",
        "google/gemma-4-26b-a4b-it:free",
        "google/gemma-4-31b-it:free",
        "openrouter/free",
    ],
    GOOGLE: [
        "gemini-3.6-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemma-4-31b-it",
        "gemma-4-26b-a4b-it",
    ],
}


def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Launch Agent...")

    parser.add_argument("--task-file", required=True, help="path to task file")
    parser.add_argument("--output", required=True, help="path to output file")
    parser.add_argument("--model-name")
    parser.add_argument("--provider-url", choices=[OPENROUTER, GOOGLE])

    args = parser.parse_args(argv)

    if args.provider_url is not None and args.model_name is None:
        parser.error("--model-name is required with --provider-url.")

    if args.provider_url is None:
        args.provider_url = questionary.select(
            "Choose a provider:",
            choices=[
                questionary.Choice("OpenRouter", OPENROUTER),
                questionary.Choice("Google", GOOGLE),
            ],
        ).ask()
        if args.provider_url is None:
            parser.error("Provider selection was cancelled.")

    if args.model_name is None:
        models = MODELS_BY_PROVIDER[args.provider_url]
        args.model_name = questionary.select(
            "Choose a model:",
            choices=models,
        ).ask()
        if args.model_name is None:
            parser.error("Model selection was cancelled.")
        if not args.model_name.strip():
            parser.error("Model name cannot be empty.")

    return args
