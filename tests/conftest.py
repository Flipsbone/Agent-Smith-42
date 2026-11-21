# tests/conftest.py
import subprocess

import pytest

from mcp_tools_swebench_ import MCPServer

SRC = "def foo():\n    return 1\n\n\nclass Bar:\n    pass\n\n\nx = foo()\n"


def git(repo, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=repo, check=True, capture_output=True,
    )


@pytest.fixture
def repo(tmp_path, monkeypatch):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "mod.py").write_text(SRC)
    (tmp_path / "README.md").write_text("hello\n")
    git(tmp_path, "init")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-m", "init")
    monkeypatch.setenv("TESTBED_PATH", str(tmp_path))
    return tmp_path


@pytest.fixture
def srv(repo):
    return MCPServer()