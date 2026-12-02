import argparse
from contextlib import contextmanager
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterator


ROOT = Path(__file__).resolve().parent
ROOT_LOG_DIR = ROOT / "logs"
TASK_FILENAME = re.compile(r"(\d+)_swebench_task\.json$")


def load_config(path: Path) -> tuple[dict[str, str], list[dict[str, str]]]:
    with path.open(encoding="utf-8") as config_file:
        config: Any = json.load(config_file)

    if not isinstance(config, dict):
        raise ValueError("models.json must contain a JSON object.")

    providers = config.get("providers")
    models = config.get("models")
    if not isinstance(providers, dict) or not isinstance(models, list):
        raise ValueError(
            "models.json must define a providers object and models array."
        )

    valid_providers: dict[str, str] = {}
    for name, url in providers.items():
        if not isinstance(name, str) or not isinstance(url, str) or not url:
            raise ValueError(
                "Provider names and URLs must be non-empty strings."
            )
        valid_providers[name] = url

    valid_models: list[dict[str, str]] = []
    seen_names: set[str] = set()
    seen_folders: set[str] = set()
    for model in models:
        if not isinstance(model, dict):
            raise ValueError("Each model entry must be an object.")
        name = model.get("name")
        provider = model.get("provider")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Each model must have a non-empty name.")
        if not isinstance(provider, str) or provider not in valid_providers:
            raise ValueError(
                f"Unknown provider for model {name!r}: {provider!r}"
            )

        folder = name.split("/", 1)[-1]
        if folder in {"", ".", ".."} or "/" in folder or "\\" in folder:
            raise ValueError(
                f"Model name does not produce a valid folder: {name!r}"
            )
        if name in seen_names or folder in seen_folders:
            raise ValueError(
                f"Duplicate model name or result folder: {name!r}"
            )
        seen_names.add(name)
        seen_folders.add(folder)
        valid_models.append(
            {"name": name, "provider": provider, "folder": folder}
        )

    if not valid_models:
        raise ValueError("models.json must contain at least one model.")
    return valid_providers, valid_models


def find_tasks(task_dir: Path) -> list[tuple[int, Path]]:
    tasks: list[tuple[int, Path]] = []
    for path in task_dir.iterdir():
        match = TASK_FILENAME.fullmatch(path.name)
        if match and path.is_file():
            tasks.append((int(match.group(1)), path.resolve()))
    tasks.sort(key=lambda item: item[0])
    if not tasks:
        raise ValueError(
            f"No <N>_swebench_task.json files found in {task_dir}."
        )
    return tasks


def append_stream(path: Path, content: str) -> None:
    if not content:
        return
    with path.open("a", encoding="utf-8") as log_file:
        log_file.write(content)
        if not content.endswith("\n"):
            log_file.write("\n")


@contextmanager
def isolated_agent_logs(destination: Path) -> Iterator[None]:
    with tempfile.TemporaryDirectory(prefix="swebench-logs-") as temp_dir:
        backup_dir = Path(temp_dir) / "previous_logs"
        had_previous_logs = ROOT_LOG_DIR.exists()
        if had_previous_logs:
            os.replace(ROOT_LOG_DIR, backup_dir)

        try:
            ROOT_LOG_DIR.mkdir(parents=True, exist_ok=True)
            yield
        finally:
            try:
                if ROOT_LOG_DIR.exists():
                    for filename in ("agent.log", "error.log"):
                        source = ROOT_LOG_DIR / filename
                        if source.is_file():
                            shutil.copy2(source, destination / filename)
                    shutil.rmtree(ROOT_LOG_DIR)
            finally:
                if had_previous_logs:
                    os.replace(backup_dir, ROOT_LOG_DIR)


def run_case(
    task: Path,
    task_number: int,
    model: dict[str, str],
    provider_url: str,
    output_dir: Path,
) -> bool:
    case_dir = output_dir / model["folder"] / f"{task_number}_task"
    logs_dir = case_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    solution_path = case_dir / "solution_output.json"
    agent_log = logs_dir / "agent.log"
    error_log = logs_dir / "error.log"
    validation_log = logs_dir / "validation.log"

    # Prevent a failed rerun from validating its previous solution.
    for old_output in (solution_path, agent_log, error_log, validation_log):
        old_output.unlink(missing_ok=True)

    environment = dict(os.environ)
    agent_command = [
        "uv",
        "run",
        "python",
        "-m",
        "agent_swebench",
        "--task-file",
        str(task),
        "--output",
        str(solution_path.resolve()),
        "--model-name",
        model["name"],
        "--provider-url",
        provider_url,
    ]

    print(f"[{model['name']} / task {task_number}] Running agent", flush=True)
    try:
        with isolated_agent_logs(logs_dir):
            agent_result = subprocess.run(
                agent_command,
                cwd=ROOT / "student",
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
        agent_returncode = agent_result.returncode
        append_stream(agent_log, agent_result.stdout)
        append_stream(error_log, agent_result.stderr)
    except OSError as error:
        agent_returncode = 1
        append_stream(error_log, f"Could not start agent: {error}")

    agent_log.touch(exist_ok=True)
    error_log.touch(exist_ok=True)

    if solution_path.is_file():
        validation_command = [
            "uv",
            "run",
            "moulinette_eval",
            "validate",
            "swebench",
            str(task),
            str(solution_path.resolve()),
        ]
        try:
            validation_result = subprocess.run(
                validation_command,
                cwd=ROOT / "moulinette",
                capture_output=True,
                text=True,
                check=False,
            )
            passed = validation_result.returncode == 0
            validation_details = (
                validation_result.stdout + validation_result.stderr
            )
            validation_log.write_text(
                f"{'PASS' if passed else 'FAIL'} "
                f"(exit code {validation_result.returncode})\n"
                f"{validation_details}",
                encoding="utf-8",
            )
        except OSError as error:
            passed = False
            validation_log.write_text(
                f"FAIL (could not start moulinette): {error}\n",
                encoding="utf-8",
            )
    else:
        passed = False
        validation_log.write_text(
            "FAIL (agent did not produce solution_output.json)\n",
            encoding="utf-8",
        )

    if agent_returncode != 0:
        append_stream(error_log, f"Agent exited with code {agent_returncode}.")

    print(
        f"[{model['name']} / task {task_number}] "
        f"{'PASS' if passed else 'FAIL'}",
        flush=True,
    )
    return passed and agent_returncode == 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run the SWE-bench agent across configured models and tasks."
        )
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT / "models.json",
        help="model/provider configuration (default: models.json)",
    )
    parser.add_argument(
        "--tasks-dir",
        type=Path,
        default=ROOT / "tasks",
        help="directory containing <N>_swebench_task.json files",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "benchmark_result",
        help="result directory (default: benchmark_result)",
    )
    args = parser.parse_args()

    try:
        providers, models = load_config(args.config.resolve())
        tasks = find_tasks(args.tasks_dir.resolve())
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Benchmark setup failed: {error}", file=sys.stderr)
        return 2

    output_dir = args.output_dir.resolve()
    try:
        for model in models:
            for task_number, _ in tasks:
                logs_dir = (
                    output_dir
                    / model["folder"]
                    / f"{task_number}_task"
                    / "logs"
                )
                logs_dir.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        print(f"Could not create result directories: {error}", file=sys.stderr)
        return 2

    all_passed = True
    for model in models:
        for task_number, task in tasks:
            try:
                case_passed = run_case(
                    task=task,
                    task_number=task_number,
                    model=model,
                    provider_url=providers[model["provider"]],
                    output_dir=output_dir,
                )
            except OSError as error:
                print(
                    f"[{model['name']} / task {task_number}] "
                    f"Could not complete case: {error}",
                    file=sys.stderr,
                    flush=True,
                )
                case_passed = False
            all_passed = all_passed and case_passed

    print(f"Benchmark results: {output_dir}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
