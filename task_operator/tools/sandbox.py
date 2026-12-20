"""Sandboxing (Ch 7): limits on what tools may touch, beyond argument checks.

Validation checks the *shape* of the input; the sandbox decides what a tool
may do with valid input. Every path the model sends goes through
SandboxConfig.resolve() before any file is opened.
"""

from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass
from pathlib import Path

from task_operator.config import get_config
from task_operator.tools.registry import ToolError

# Never readable, even inside an allowed folder: secrets and git internals.
# (Mirrors the .env deny rules in .claude/settings.json.)
BLOCKED_NAMES = (".env", ".env.*", ".git")


def _inside(path: Path, folder: Path) -> bool:
    """True if `path` is `folder` or below it. Compares whole path parts, so
    /project2 is not inside /project (a plain startswith() would say it is)."""
    p, f = os.path.normcase(path), os.path.normcase(folder)
    try:
        return os.path.commonpath([p, f]) == f
    except ValueError:  # different drives on Windows
        return False


@dataclass(frozen=True)
class SandboxConfig:
    """The boundaries for file tools: which folders, and how much to read."""

    allowed_dirs: tuple[Path, ...]
    max_file_chars: int = 10_000
    max_entries: int = 200

    def __post_init__(self) -> None:
        if not self.allowed_dirs:
            raise ValueError("SandboxConfig needs at least one allowed folder.")
        # Resolve once, so later comparisons use real, absolute paths.
        resolved = tuple(Path(d).resolve() for d in self.allowed_dirs)
        object.__setattr__(self, "allowed_dirs", resolved)

    @classmethod
    def from_config(cls) -> SandboxConfig:
        """Folders from TASK_OPERATOR_ALLOWED_DIRS (separated by os.pathsep,
        ';' on Windows), or the current folder when it's not set."""
        raw = get_config()["TASK_OPERATOR_ALLOWED_DIRS"]
        dirs = [d.strip() for d in raw.split(os.pathsep) if d.strip()]
        return cls(allowed_dirs=tuple(dirs or [os.getcwd()]))

    @property
    def root(self) -> Path:
        """Where relative paths start from: the first allowed folder."""
        return self.allowed_dirs[0]

    def describe(self) -> str:
        """The boundaries in words, for tool descriptions, so the model knows
        them up front instead of finding out by trial and error."""
        folders = ", ".join(str(d) for d in self.allowed_dirs)
        return (
            f"Only paths inside these folders are accessible: {folders}. "
            f"Relative paths start from {self.root}. "
            "Secret files (.env, .env.*) and .git are never accessible."
        )

    def resolve(self, path: str) -> Path:
        """Turn a path from the model into a real path inside the sandbox, or
        raise ToolError. Resolving first (like os.path.realpath) means '..'
        and symlinks can't be used to step outside."""
        candidate = Path(path)
        if not candidate.is_absolute():
            candidate = self.root / candidate
        resolved = candidate.resolve()
        folder = next((d for d in self.allowed_dirs if _inside(resolved, d)), None)
        if folder is None:
            raise ToolError(
                f"access denied: {path!r} is outside the allowed folders. {self.describe()}"
            )
        if self.is_blocked(resolved.relative_to(folder)):
            raise ToolError(f"access denied: {path!r} is a protected file (secrets and .git).")
        return resolved

    def is_blocked(self, relative: Path) -> bool:
        """True if any part of the path matches a blocked name, or contains ':'.
        On Windows 'name:stream' opens a hidden stream of that file, which the
        name check alone would miss."""
        return any(
            ":" in part or fnmatch.fnmatch(part, pattern)
            for part in relative.parts
            for pattern in BLOCKED_NAMES
        )

    def display(self, path: Path) -> str:
        """A short path for results: relative to the root when possible."""
        if _inside(path, self.root):
            return path.relative_to(self.root).as_posix() or "."
        return str(path)
