"""Tests for the sandbox: which paths file tools may touch."""

import os

import pytest

from task_operator.config import get_config
from task_operator.tools import SandboxConfig, ToolError


@pytest.fixture
def project(tmp_path):
    """A fake project folder with a file, a secret and a sibling folder."""
    root = tmp_path / "project"
    (root / "src").mkdir(parents=True)
    (root / "src" / "app.py").write_text("print('hi')\n", encoding="utf-8")
    (root / ".env").write_text("ANTHROPIC_API_KEY=secret\n", encoding="utf-8")
    (tmp_path / "project2").mkdir()
    (tmp_path / "project2" / "other.txt").write_text("not yours\n", encoding="utf-8")
    return root


def test_relative_and_absolute_paths_inside_are_allowed(project):
    """Relative paths start from the first allowed folder; absolute paths
    inside it work too."""
    sandbox = SandboxConfig(allowed_dirs=(project,))
    expected = (project / "src" / "app.py").resolve()
    assert sandbox.resolve("src/app.py") == expected
    assert sandbox.resolve(str(expected)) == expected


@pytest.mark.parametrize("path", ["../project2/other.txt", "src/../../project2/other.txt"])
def test_dot_dot_cannot_escape(project, path):
    """'..' is resolved before the check, so it can't be used to step out."""
    with pytest.raises(ToolError, match="outside the allowed folders"):
        SandboxConfig(allowed_dirs=(project,)).resolve(path)


def test_sibling_folder_with_same_prefix_is_outside(project):
    """/project2 is not inside /project, even though the text starts the
    same - the bug a plain startswith() check would have."""
    with pytest.raises(ToolError, match="outside"):
        SandboxConfig(allowed_dirs=(project,)).resolve(str(project.parent / "project2" / "other.txt"))


@pytest.mark.parametrize("path", [".env", ".env.local", ".git/config", "src/.env"])
def test_secrets_and_git_are_blocked(project, path):
    """Secrets and git internals are never readable, even inside the project."""
    with pytest.raises(ToolError, match="protected"):
        SandboxConfig(allowed_dirs=(project,)).resolve(path)


@pytest.mark.parametrize(
    "path", [".env::$DATA", ".env:notes", ".ENV", ".git::$INDEX_ALLOCATION/config", "src/app.py:notes"]
)
def test_other_windows_spellings_are_blocked(project, path):
    """Windows ignores case, and 'name:stream' is a second spelling of a file.
    Neither gets past the block."""
    (project / ".git").mkdir()
    with pytest.raises(ToolError, match="protected"):
        SandboxConfig(allowed_dirs=(project,)).resolve(path)


def test_symlink_pointing_outside_is_denied(project):
    """A link inside the project that points outside is followed, then denied."""
    link = project / "escape"
    try:
        os.symlink(project.parent / "project2", link, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("creating symlinks needs extra rights on this machine")
    with pytest.raises(ToolError, match="outside"):
        SandboxConfig(allowed_dirs=(project,)).resolve("escape/other.txt")


def test_several_allowed_folders(project):
    """With two allowed folders, paths in either one are accepted."""
    sandbox = SandboxConfig(allowed_dirs=(project, project.parent / "project2"))
    assert sandbox.resolve(str(project.parent / "project2" / "other.txt")).name == "other.txt"


def test_describe_names_the_folders(project):
    """describe() is what the tool descriptions use to tell the model the limits."""
    text = SandboxConfig(allowed_dirs=(project,)).describe()
    assert str(project.resolve()) in text
    assert ".env" in text


def test_from_config_reads_allowed_dirs(monkeypatch, project):
    """TASK_OPERATOR_ALLOWED_DIRS lists folders separated by os.pathsep."""
    other = project.parent / "project2"
    monkeypatch.setenv("TASK_OPERATOR_ALLOWED_DIRS", f"{project}{os.pathsep}{other}")
    get_config.cache_clear()
    assert SandboxConfig.from_config().allowed_dirs == (project.resolve(), other.resolve())


def test_empty_allowed_dirs_is_a_mistake():
    """A sandbox with no folders would allow nothing; refuse to build it."""
    with pytest.raises(ValueError):
        SandboxConfig(allowed_dirs=())
