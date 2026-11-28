"""Apply the local Docker archive ownership fix to vendored Moulinette."""

from pathlib import Path


SOURCE = Path("moulinette/moulinette/swebench/interact.py")


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Expected one {label} occurrence, found {count}")
    return text.replace(old, new, 1)


def main() -> None:
    source = SOURCE.read_text(encoding="utf-8")
    if "def _copy_text_to_container(" in source:
        return

    source = replace_once(
        source,
        "import sys\n",
        "import sys\nimport io\nimport tarfile\n",
        "sys import",
    )
    source = replace_once(
        source,
        (
            "from swebench.harness.docker_utils import copy_to_container, "
            "exec_run_with_timeout"
        ),
        "from swebench.harness.docker_utils import exec_run_with_timeout",
        "docker_utils import",
    )
    source = replace_once(
        source,
        "DEFAULT_SPLIT = \"test\"\n\n\nclass InteractSweBench:",
        '''DEFAULT_SPLIT = "test"


def _copy_text_to_container(
    container, content: str, destination: Path
) -> None:
    """Copy UTF-8 text without propagating host UID/GID into the container.

    Docker's archive endpoint may fail to chown files to host IDs that are not
    mapped inside the container (notably with rootless or user-namespaced
    Docker). Normalize ownership in the tar header to root instead.
    """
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


class InteractSweBench:''',
        "container helper insertion point",
    )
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
    SOURCE.write_text(source, encoding="utf-8")


if __name__ == "__main__":
    main()
