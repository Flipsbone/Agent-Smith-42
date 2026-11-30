import logging
import subprocess
import sys
import os
import uuid
from pathlib import Path
from types import TracebackType
from agent_common.errors import DockerError
from agent_common.logger import setup_logging


logger = logging.getLogger(__name__)


class SWEBenchDockerManager:

    def __init__(
            self, docker_image: str,
            eval_script: str, mcp_tools_path: Path,
            repo: str) -> None:

        self.docker_image: str = docker_image
        self.eval_script: str = eval_script
        self.mcp_tools_path: Path = mcp_tools_path
        self.repo: str = repo
        self.container_name: str = f"agent_swe_{uuid.uuid4().hex[:8]}"
        self._proc: subprocess.Popen[bytes] | None = None

    def _image_exists(self) -> bool:
        try:
            logger.info("Image exist")
            result = subprocess.run(
                [
                    "docker",
                    "image",
                    "inspect",
                    self.docker_image
                ],
                capture_output=True)
            return result.returncode == 0
        except OSError as error:
            raise DockerError(f"Docker CLI unavailable: {error}") from error

    def _download_docker_image(self) -> None:
        if self._image_exists():
            return
        logger.info("Download docker image")
        try:
            subprocess.run(
                [
                    "docker",
                    "pull",
                    self.docker_image
                ],
                check=True)
        except (FileNotFoundError, subprocess.CalledProcessError) as error:
            raise DockerError(f"Failed to pull '{self.docker_image}' {error}")

    def start_container(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            return
        self._download_docker_image()
        logger.info("start container")
        try:
            self._proc = subprocess.Popen(
                [
                    "docker",
                    "run",
                    "-i",
                    "--rm",
                    "--init",
                    "--name",
                    self.container_name,
                    self.docker_image,
                    "sh",
                    "-c",
                    "mkdir -p /tmp/agent && cat"
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL)
            self._wait_until_ready()
        except OSError as error:
            raise DockerError(
                f"Failed to start '{self.container_name}': {error}")

    def _wait_until_ready(self) -> None:
        if (
            self._proc is None or
                self._proc.stdin is None or
                self._proc.stdout is None):
            raise DockerError("Container process pipes are not initialized")
        logger.info("Wait until ready")
        try:
            self._proc.stdin.write(b"ready\n")
            self._proc.stdin.flush()
            response = self._proc.stdout.readline()
            logger.info(response)
        except OSError as error:
            raise DockerError(
                f"Container '{self.container_name}' failed to start: {error}")
        if response != b"ready\n":
            raise DockerError(
                f"Container '{self.container_name}' exit before beeing ready")

    def copy_eval_script(self) -> None:
        try:
            subprocess.run(
                [
                    "docker",
                    "exec",
                    "-i",
                    self.container_name,
                    "sh",
                    "-c",
                    "cat > /tmp/eval.sh"
                ],
                input=self.eval_script,
                check=True,
                capture_output=True,
                text=True
            )
        except subprocess.CalledProcessError as error:
            raise DockerError(
                f"Failed to write eval_script in container: {error.stderr}")

    def _ensure_ripgrep(self) -> None:
        try:
            subprocess.run(
                [
                    "docker",
                    "exec",
                    self.container_name,
                    "sh",
                    "-c",
                    "command -v rg >/dev/null 2>&1 || "
                    "(apt-get update && "
                    "apt-get install -y --no-install-recommends ripgrep)",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
        except (OSError, subprocess.CalledProcessError) as error:
            details = getattr(error, "stderr", None) or str(error)
            raise DockerError(
                f"Failed to ensure ripgrep in container: {details}"
            ) from error

    def get_mcp_command(self) -> list[str]:
        return [
            "uv",
            "run",
            "python",
            "-u",
            str(self.mcp_tools_path),
        ]

    def get_mcp_env(self) -> dict[str, str]:
        allowed_keys: list[str] = [
            "PATH",
            "HOME",
            "DOCKER_HOST",
            "XDG_RUNTIME_DIR"
        ]
        env: dict[str, str] = {}
        for key in allowed_keys:
            value = os.environ.get(key)
            if value is not None:
                env[key] = value
        env["CONTAINER_NAME"] = self.container_name
        env["TESTBED_PATH"] = "/testbed"
        env["REPO_NAME"] = self.repo
        env["PYTHON_ENV"] = self._detect_python()
        # env["TEST_COMMAND"] = self._extract_test_command()
        return env

    def _detect_python(self) -> str:
        env_project: list[str] = [
            "/opt/miniconda3/envs/testbed/bin/python",
            "/testbed/.venv/bin/python",
            "/testbed/venv/bin/python",
            "python",
            "python3",
        ]
        for py in env_project:
            proc = subprocess.run(
                ["docker", "exec", self.container_name, py, "--version"],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode == 0:
                version = proc.stdout.strip() or proc.stderr.strip()
                return f"{py} ({version})"
        return "unknown"

    # def _extract_test_command(self) -> str:
    #     in_block = False
    #     commands: list[str] = []
    #     for line in self.eval_script.splitlines():
    #         if "Start Test Output" in line:
    #             in_block = True
    #             continue
    #         if "End Test Output" in line:
    #             break
    #         if in_block and line.strip():
    #             commands.append(line.strip())
    #     return "\n".join(commands) or "unknown"

    def stop_container(self) -> None:
        logger.info("stop container")
        if self._proc is None:
            return
        try:
            if self._proc.stdin is not None:
                self._proc.stdin.close()
            if self._proc.stdout is not None:
                self._proc.stdout.close()
            if self._proc.stderr is not None:
                self._proc.stderr.close()
            self._proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self._proc.kill()
            self._proc.wait()
        finally:
            self._proc = None

    def __enter__(self) -> "SWEBenchDockerManager":
        self.start_container()
        try:
            self.copy_eval_script()
            self._ensure_ripgrep()
        except BaseException:
            self.stop_container()
            raise
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self.stop_container()


def main() -> None:
    setup_logging()
    image = (
        "swebench/"
        "sweb.eval.x86_64.django_1776_django-11066:latest")
    mcp_tools_path = (
        Path(__file__).resolve().parents[2] / "mcp_tools_swebench.py")
    if not mcp_tools_path.is_file():
        raise FileNotFoundError(f"MCP server not found: {mcp_tools_path}")

    docker = SWEBenchDockerManager(
        docker_image=image,
        eval_script="a",
        mcp_tools_path=mcp_tools_path,
        repo="s",
    )
    try:
        with docker:
            logging.info("ready docker")
            logging.info("DOCKER SCRIPT")
            check = subprocess.run(
                [
                    "docker",
                    "exec",
                    docker.container_name,
                    "cat",
                    "/tmp/eval.sh",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            logging.info(f"Docker content: {check.stdout}")
            print(f"MCP Command: {docker.get_mcp_command()}")

    except DockerError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
