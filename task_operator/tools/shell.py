"""Tool: a few read-only shell commands, always inside the sandbox.

The allowlist is the safety limit: a command or flag that isn't listed is
refused. Only commands that show metadata are listed. Ones that print file
contents (git diff, git show, git grep) could reveal files the sandbox blocks.
"""

from __future__ import annotations

import os
import shlex
import subprocess

from pydantic import BaseModel, ConfigDict, Field

from task_operator.tools.registry import ToolError
from task_operator.tools.sandbox import SandboxConfig

# Command -> the flags it may use.
ALLOWED_COMMANDS: dict[str, tuple[str, ...]] = {
    "git status": ("--short",),
    "git log": ("--oneline", "--stat", "-n"),
    "git ls-files": (),
}
TIMEOUT_SECONDS = 10


class ShellArgs(BaseModel):
    """Arguments for shell_command."""

    model_config = ConfigDict(extra="forbid")

    command: str = Field(
        min_length=1,
        max_length=500,
        description="The command line, with forward slashes in paths. "
        "Example: 'git log --oneline -n 5'.",
    )


class CommandOutput(BaseModel):
    """What shell_command returns."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    command: str
    output: str
    truncated: bool = Field(description="True if only the start of the output is included")


def describe_commands() -> str:
    """The allowlist in words, for the tool description and error messages."""
    return "; ".join(
        f"{name} (flags: {', '.join(flags) or 'none'})" for name, flags in ALLOWED_COMMANDS.items()
    )


def _check(command: str, sandbox: SandboxConfig) -> list[str]:
    """Split `command` into arguments, refusing anything not allowed."""
    try:
        argv = shlex.split(command)
    except ValueError as e:
        raise ToolError(f"cannot parse {command!r}: {e}. Check the quotes.") from None
    flags = ALLOWED_COMMANDS.get(" ".join(argv[:2]))
    if flags is None:
        raise ToolError(f"command not allowed: {command!r}. Allowed: {describe_commands()}.")
    for arg in argv[2:]:
        if not arg.startswith("-"):
            sandbox.resolve(arg)  # may be a path: raises if it's outside or protected
        elif arg not in flags:
            raise ToolError(f"flag not allowed: {arg!r}. Allowed: {describe_commands()}.")
    return argv


def shell_command(command: str, *, sandbox: SandboxConfig) -> CommandOutput:
    """Run one allowlisted command in the project folder."""
    argv = _check(command, sandbox)
    # Stop git from using a repository above the project folder.
    env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(sandbox.root.parent)}
    try:
        # A list and no shell: pipes, ';' and '>' are plain text, never run.
        done = subprocess.run(
            argv,
            cwd=sandbox.root,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_SECONDS,
            check=False,  # a failure is reported below, as a ToolError
        )
    except subprocess.TimeoutExpired:
        raise ToolError(
            f"{command!r} took longer than {TIMEOUT_SECONDS} seconds and was stopped. "
            "Ask for less, e.g. with -n or a path."
        ) from None
    if done.returncode != 0:
        raise ToolError(f"{command!r} failed (exit code {done.returncode}): {done.stderr.strip()[:500]}")
    limit = sandbox.max_file_chars
    return CommandOutput(
        command=command, output=done.stdout[:limit], truncated=len(done.stdout) > limit
    )
