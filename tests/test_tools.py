import json
import re
import subprocess

import pytest

import mcp_tools_swebench_ as mod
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


# ------------------------------------------------------------- read_file
def test_read_file_range(srv):
    out = srv.read_file("pkg/mod.py", 1, 2)
    assert out == "1: def foo():\n2:     return 1"


def test_read_file_absolute_path(srv):
    out = srv.read_file(f"{srv.root}/README.md", 1, 1)
    assert out == "1: hello"


def test_read_file_errors(srv):
    assert srv.read_file("nope.py").startswith("ReadFileError")
    assert "beyond end of file" in srv.read_file("README.md", 99, 100)
    assert "before start_line" in srv.read_file("pkg/mod.py", 5, 2)


def test_read_file_truncation(srv, repo):
    (repo / "big.txt").write_text("\n".join(["x"] * 600))
    out = srv.read_file("big.txt")
    assert "truncated" in out and "start_line=501" in out


# ------------------------------------------------------------- edit_file
def test_edit_file_ok(srv, repo):
    out = srv.edit_file("pkg/mod.py", "return 1", "return 2")
    assert "replaced" in out and "WARNING" not in out
    assert "return 2" in (repo / "pkg" / "mod.py").read_text()


def test_edit_file_not_found(srv):
    out = srv.edit_file("pkg/mod.py", "zzz", "y")
    assert out.startswith("EditFileError")


def test_edit_file_multiple_occurrences(srv):
    out = srv.edit_file("pkg/mod.py", "foo", "baz")
    assert "occurrences found" in out


def test_edit_file_syntax_warning(srv):
    out = srv.edit_file("pkg/mod.py", "def foo():", "def foo(:")
    assert "syntax error" in out


def test_edit_file_keeps_crlf(srv, repo):
    p = repo / "win.txt"
    p.write_bytes(b"a\r\nb\r\n")
    srv.edit_file("win.txt", "a", "z")
    assert p.read_bytes() == b"z\r\nb\r\n"


# ------------------------------------------------------------ list_files
def test_list_files(srv):
    out = srv.list_files("pkg", "*.py")
    assert out == f"{srv.root}/pkg/mod.py"


def test_list_files_errors(srv):
    assert srv.list_files("nope").startswith("ListFilesError")
    assert srv.list_files(".", "*.zzz") == "No matches found"


# ----------------------------------------------------------- search tools
def test_search_code_format(srv):
    out = srv.search_code("return", "*.py")
    assert re.fullmatch(r"/.*/pkg/mod\.py:2 return 1", out)


def test_search_code_no_match(srv):
    assert srv.search_code("zzzzzz") == "No matches found"


def test_search_definition(srv):
    assert srv.search_function_or_class_definition_in_code(
        "foo"
    ).endswith("mod.py:1 def foo():")
    assert "class Bar" in srv.search_function_or_class_definition_in_code(
        "Bar"
    )


def test_search_definition_invalid_name(srv):
    out = srv.search_function_or_class_definition_in_code("a b")
    assert out.startswith("SearchError")


def test_find_references_excludes_definition(srv):
    out = srv.find_references("foo", "pkg/mod.py", 1)
    assert "mod.py:9" in out and "mod.py:1 " not in out


def test_find_references_bad_args(srv):
    assert srv.find_references("a-b", "x.py", 1).startswith("SearchError")
    assert srv.find_references("foo", "x.py", 0).startswith("SearchError")


# ------------------------------------------------------------- run_tests
def test_run_tests(srv, tmp_path_factory, monkeypatch):
    script = tmp_path_factory.mktemp("s") / "eval.sh"
    script.write_text("echo OUT; echo ERR >&2; exit 3\n")
    monkeypatch.setattr(mod, "EVAL_SCRIPT", str(script))
    out = srv.run_tests()
    assert "Exit code: 3" in out and "OUT" in out and "ERR" in out


def test_run_tests_missing_script(srv, monkeypatch):
    monkeypatch.setattr(mod, "EVAL_SCRIPT", "/nonexistent.sh")
    assert "Exit code: 127" in srv.run_tests() or "Error" in srv.run_tests()


# ------------------------------------------------------------- get_patch
def test_get_patch_no_changes(srv):
    assert srv.get_patch() == "No changes"


def test_get_patch_with_edit_and_new_file(srv, repo):
    srv.edit_file("pkg/mod.py", "return 1", "return 2")
    (repo / "new.py").write_text("y = 1\n")
    out = srv.get_patch()
    assert "+    return 2" in out and "new.py" in out


# ----------------------------------------------------------- run_command
def test_run_command(srv):
    res = json.loads(srv.run_command("echo hi; echo err >&2; exit 4"))
    assert res == {"stdout": "hi\n", "stderr": "err\n", "returncode": 4}


def test_run_command_workdir(srv):
    res = json.loads(srv.run_command("pwd", "pkg"))
    assert res["stdout"].strip() == f"{srv.root}/pkg"


def test_run_command_bad_workdir(srv):
    res = json.loads(srv.run_command("ls", "nope"))
    assert res["returncode"] == 1 and "RunCommandError" in res["stderr"]


def test_run_command_timeout(srv, monkeypatch):
    monkeypatch.setattr(mod, "COMMAND_TIMEOUT", 1)
    res = json.loads(srv.run_command("sleep 5"))
    assert res["returncode"] == 124