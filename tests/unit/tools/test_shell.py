"""Tests for shell_command: what it runs, and what it refuses before running."""

import subprocess

import pytest

from task_operator.tools import SandboxConfig, ToolError
from task_operator.tools.shell import shell_command


@pytest.fixture
def repo(tmp_path):
    """A git repository with one untracked file, inside a parent folder."""
    root = tmp_path / "project"
    root.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    (root / "app.py").write_text("print('hi')\n", encoding="utf-8")
    return root


@pytest.fixture
def no_run(monkeypatch):
    """Fail the test if a refused command gets as far as being run."""

    def run(*args, **kwargs):
        pytest.fail(f"should have been refused, but ran: {args}")

    monkeypatch.setattr(subprocess, "run", run)


def test_runs_an_allowed_command_in_the_project_folder(repo):
    """An allowed command runs in the sandbox root and returns its output."""
    result = shell_command("git status --short", sandbox=SandboxConfig(allowed_dirs=(repo,)))
    assert result.output == "?? app.py\n"
    assert result.truncated is False


def test_long_output_is_cut_and_marked(repo):
    """Output has the same size limit as read_file."""
    sandbox = SandboxConfig(allowed_dirs=(repo,), max_file_chars=4)
    result = shell_command("git status --short", sandbox=sandbox)
    assert result.output == "?? a"
    assert result.truncated is True


@pytest.mark.parametrize("command", ["rm -rf src", "git push", "git diff", "git", "echo hi"])
def test_other_commands_are_refused(no_run, tmp_path, command):
    """Anything off the allowlist is refused, and the error says what works."""
    with pytest.raises(ToolError, match="command not allowed.*git status"):
        shell_command(command, sandbox=SandboxConfig(allowed_dirs=(tmp_path,)))


@pytest.mark.parametrize("command", ["git log -p", "git log --output=x.txt", "git status --short -v"])
def test_other_flags_are_refused(no_run, tmp_path, command):
    """Flags are allowlisted too: -p prints file contents, --output writes a file."""
    with pytest.raises(ToolError, match="flag not allowed"):
        shell_command(command, sandbox=SandboxConfig(allowed_dirs=(tmp_path,)))


def test_paths_go_through_the_sandbox(no_run, tmp_path):
    """Path arguments follow the same rules as the file tools."""
    sandbox = SandboxConfig(allowed_dirs=(tmp_path,))
    with pytest.raises(ToolError, match="outside"):
        shell_command("git log ../other", sandbox=sandbox)
    with pytest.raises(ToolError, match="protected"):
        shell_command("git ls-files .git/config", sandbox=sandbox)


def test_unclosed_quote_is_explained(no_run, tmp_path):
    with pytest.raises(ToolError, match="Check the quotes"):
        shell_command("git log 'oops", sandbox=SandboxConfig(allowed_dirs=(tmp_path,)))


def test_chaining_is_not_interpreted(repo):
    """There is no shell: '&&' is handed to git as text, so nothing else runs."""
    result = shell_command(
        "git ls-files && mkdir hacked", sandbox=SandboxConfig(allowed_dirs=(repo,))
    )
    assert result.output == ""
    assert not (repo / "hacked").exists()


def test_failed_command_reports_why(repo):
    """git's own message goes to the model: this repository has no commits."""
    with pytest.raises(ToolError, match="exit code 128.*does not have any commits"):
        shell_command("git log", sandbox=SandboxConfig(allowed_dirs=(repo,)))


def test_repository_above_the_project_is_not_used(repo):
    """A sandbox on a subfolder can't see the history of the repo around it."""
    (repo / "sub").mkdir()
    with pytest.raises(ToolError, match="not a git repository"):
        shell_command("git status", sandbox=SandboxConfig(allowed_dirs=(repo / "sub",)))


def test_slow_command_is_stopped(monkeypatch, tmp_path):
    """A timeout becomes advice to the model, not a hung agent."""

    def slow(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", slow)
    with pytest.raises(ToolError, match="took longer than 10 seconds"):
        shell_command("git status", sandbox=SandboxConfig(allowed_dirs=(tmp_path,)))
