import logging
import subprocess
import sys
import shutil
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

    def _copy_file(
            self,
            src: Path,
            dest: str,
            executable: bool = False) -> None:

        cmd = f"cat > {dest}"
        if executable:
            cmd += f" && chmod +x {dest}"
        try:
            subprocess.run(
                [
                    "docker",
                    "exec",
                    "-i",
                    self.container_name,
                    "sh",
                    "-c",
                    cmd
                ],
                input=src.read_bytes(),
                check=True,
                capture_output=True,
            )
        except subprocess.CalledProcessError as error:
            raise DockerError(
                f"Failed to copy '{src}' to '{dest}': {error.stderr.decode()}")

    def copy_mcp_server(self) -> None:
        uv_path = shutil.which("uv")
        if uv_path is None:
            raise DockerError("uv binary not found on host")

        self._copy_file(Path(uv_path), "/usr/local/bin/uv", executable=True)
        self._copy_file(self.mcp_tools_path, "/tmp/mcp_server.py")

    def get_mcp_command(self) -> list[str]:
        return [
            "docker",
            "exec",
            "-i",
            "-e",
            "TESTBED_PATH=/testbed",
            self.container_name,
            "uv",
            "run",
            "--python",
            "3.10",
            "--with",
            "fastmcp",
            "python",
            "-u",
            "/tmp/mcp_server.py"
        ]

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
            self.copy_mcp_server()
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
            # check = subprocess.run(
            #     [
            #       "docker",
            #       "exec",
            #       docker.container_name,
            #       "cat",
            #       "/tmp/eval.sh"],
            #     capture_output=True,
            #     text=True,
            #     check=True,
            # )
            check = subprocess.run(
                [
                    "docker", "exec", docker.container_name,
                    "uv", "run", "--python", "3.10", "--with", "mcp",
                    "python", "-c", "import mcp; print('MCP OK')",
                ],
                capture_output=True,
                text=True,
                check=True)
            logging.info(f"Docker content: {check.stdout}")
            print(f"MCP Command {docker.get_mcp_command()}")

    except DockerError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
