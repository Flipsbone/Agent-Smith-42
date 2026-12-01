"""Apply local rootless-Docker and archive-ownership fixes to Moulinette."""

from pathlib import Path


SOURCE = Path("moulinette/moulinette/swebench/interact.py")


DOCKER_HELPER = '''def _docker_client():
    """Create a Docker SDK client for the active rootless socket."""
    docker_host = os.environ.get("DOCKER_HOST")
    if docker_host:
        return docker.DockerClient(base_url=docker_host)

    runtime_dir = os.environ.get("XDG_RUNTIME_DIR")
    if runtime_dir:
        rootless_socket = Path(runtime_dir) / "docker.sock"
        if rootless_socket.exists():
            return docker.DockerClient(base_url=f"unix://{rootless_socket}")

    return docker.DockerClient(base_url="unix:///var/run/docker.sock")


'''


ARCHIVE_HELPER = '''def _copy_text_to_container(
    container, content: str, destination: Path
) -> None:
    """Copy UTF-8 text with normalized root ownership into Docker."""
    data = content.encode("utf-8")
    archive = io.BytesIO()
    member = tarfile.TarInfo(name=destination.name)
    member.size = len(data)
    member.mode = 0o644
    member.uid = 0
    member.gid = 0
    member.uname = "root"
    member.gname = "root"
    with tarfile.open(fileobj=archive, mode="w") as tar:
        tar.addfile(member, io.BytesIO(data))

    mkdir_result = container.exec_run(["mkdir", "-p", str(destination.parent)])
    if mkdir_result.exit_code != 0:
        raise RuntimeError(
            f"Could not create destination directory {destination.parent}"
        )
    if not container.put_archive(str(destination.parent), archive.getvalue()):
        raise RuntimeError(f"Could not copy {destination.name} into container")


'''


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Expected one {label} occurrence, found {count}")
    return text.replace(old, new, 1)


def main() -> None:
    source = SOURCE.read_text(encoding="utf-8")

    for import_line in ("import io\n", "import os\n", "import tarfile\n"):
        if import_line not in source:
            source = source.replace(
                "import sys\n", "import sys\n" + import_line, 1
                )

    if "def _docker_client():" not in source:
        anchor = "DEFAULT_SPLIT = \"test\"\n\n\n"
        if anchor not in source:
            raise RuntimeError("Docker helper insertion point not found")
        source = source.replace(anchor, anchor + DOCKER_HELPER, 1)

    if "def _copy_text_to_container(" not in source:
        old_import = (
            "from swebench.harness.docker_utils import copy_to_container, "
            "exec_run_with_timeout"
        )
        new = "from swebench.harness.docker_utils import exec_run_with_timeout"
        if old_import in source:
            source = replace_once(
                source,
                old_import,
                new,
                "docker_utils import",
            )
        anchor = "DEFAULT_SPLIT = \"test\"\n\n\n"
        source = source.replace(anchor, anchor + ARCHIVE_HELPER, 1)
        source = replace_once(
            source,
            '''            patch_file = Path("/tmp/patch.diff")
            patch_file.write_text(patch)
            copy_to_container(container, patch_file, Path(DOCKER_PATCH))''',
            '''            _copy_text_to_container(
                container, patch, Path(DOCKER_PATCH)
            )''',
            "patch transfer",
        )
        source = replace_once(
            source,
            '''            tmp = Path("/tmp/eval.sh")
            tmp.write_text(eval_script)
            copy_to_container(container, tmp, Path("/eval.sh"))''',
            '''            _copy_text_to_container(
                container, eval_script, Path("/eval.sh")
            )''',
            "eval script transfer",
        )

    source = source.replace("docker.from_env()", "_docker_client()")
    SOURCE.write_text(source, encoding="utf-8")


if __name__ == "__main__":
    main()
