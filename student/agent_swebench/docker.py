import subprocess
from agent_common.errors import DockerError


class SWEBenchDockerManager:

    def __init__(self, docker_image: str, eval_script: str, repo: str) -> None:
        self.docker_image: str = docker_image
        self.eval_script: str = eval_script
        self.repo: str = repo
        self.container_name: str = "agent_swe"

    def _image_exists(self) -> bool:
        result = subprocess.run(
            ["docker", "image", "inspect", self.docker_image],
            capture_output=True)
        return result.returncode == 0

    def download_docker_image(self) -> None:
        if self._image_exists():
            return
        try:
            subprocess.run(["docker", "pull", self.docker_image], check=True)
        except (FileNotFoundError, subprocess.CalledProcessError) as error:
            raise DockerError(f"Failed to pull '{self.docker_image}' {error}")

    def start_container(self) -> None:
        container = subprocess.run([
            "docker", "run", "--init", "-d",
            "--name", self.container_name, self.docker_image],
            capture_output=True, text=True)
        if container.returncode != 0:
            raise DockerError(
                f"Failed to start container '{self.container_name}': "
                f"{container.stderr}")



def main() -> None:
    docker = SWEBenchDockerManager(
        docker_image="swebench/sweb.eval.x86_64.django_1776_django-16145:latest",
        eval_script="a",
        repo="s",
    )
    try:
        docker.download_docker_image()
    except DockerError as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
