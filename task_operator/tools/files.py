"""Tools: read-only file access, always inside the sandbox.

Each function takes the SandboxConfig as a keyword argument; catalog.py binds
it, so the model only ever supplies the path.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from task_operator.tools.registry import ToolError
from task_operator.tools.sandbox import SandboxConfig

_PATH_HELP = (
    "Path relative to the project folder, or absolute. "
    "Example: 'task_operator/agent/react_loop.py'."
)


class ReadFileArgs(BaseModel):
    """Arguments for read_file."""

    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1, max_length=500, description=_PATH_HELP)


class FileContents(BaseModel):
    """What read_file returns."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str
    size_bytes: int = Field(ge=0)
    truncated: bool = Field(description="True if only the start of the file is included")
    content: str


class ListDirectoryArgs(BaseModel):
    """Arguments for list_directory."""

    model_config = ConfigDict(extra="forbid")

    path: str = Field(
        default=".",
        min_length=1,
        max_length=500,
        description="Folder to list, relative to the project folder or absolute. "
        "Use '.' for the project folder itself. Example: 'task_operator/tools'.",
    )


class DirectoryEntry(BaseModel):
    """One item in a folder."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    kind: Literal["file", "folder"]
    size_bytes: int | None = Field(default=None, description="File size; None for folders")


class DirectoryListing(BaseModel):
    """What list_directory returns."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str
    entries: list[DirectoryEntry]
    truncated: bool = Field(description="True if the folder has more entries than shown")


class CountLinesArgs(BaseModel):
    """Arguments for count_lines."""

    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1, max_length=500, description=_PATH_HELP)


class LineCount(BaseModel):
    """What count_lines returns."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str
    lines: int = Field(ge=0)


def _visible_entries(folder: Path, sandbox: SandboxConfig) -> list[Path]:
    """Folder contents without protected names, folders first, then by name."""
    items = [p for p in folder.iterdir() if not sandbox.is_blocked(Path(p.name))]
    return sorted(items, key=lambda p: (not p.is_dir(), p.name.lower()))


def _not_found(path: str, resolved: Path, sandbox: SandboxConfig) -> ToolError:
    """An error that helps the model recover: show what the folder does contain."""
    parent = resolved.parent
    if parent.is_dir():
        names = [p.name + ("/" if p.is_dir() else "") for p in _visible_entries(parent, sandbox)]
        shown = ", ".join(names[:30]) + (", ..." if len(names) > 30 else "")
        hint = f"The folder '{sandbox.display(parent)}' contains: {shown or 'nothing'}."
    else:
        hint = f"The folder '{sandbox.display(parent)}' does not exist either."
    return ToolError(f"file not found: {path!r}. {hint} Check the path, or use list_directory.")


def _open_text_file(path: str, sandbox: SandboxConfig) -> Path:
    """Resolve `path` in the sandbox and check it is an existing file."""
    resolved = sandbox.resolve(path)
    if resolved.is_dir():
        raise ToolError(f"{path!r} is a folder, not a file. Use list_directory to see what's in it.")
    if not resolved.is_file():
        raise _not_found(path, resolved, sandbox)
    return resolved


def read_file(path: str, *, sandbox: SandboxConfig) -> FileContents:
    """Read a text file, cut to sandbox.max_file_chars characters."""
    resolved = _open_text_file(path, sandbox)
    limit = sandbox.max_file_chars
    try:
        with resolved.open(encoding="utf-8") as f:
            text = f.read(limit + 1)
    except UnicodeDecodeError:
        raise ToolError(
            f"{path!r} is not a UTF-8 text file (binary?). read_file only reads text."
        ) from None
    return FileContents(
        path=sandbox.display(resolved),
        size_bytes=resolved.stat().st_size,
        truncated=len(text) > limit,
        content=text[:limit],
    )


def list_directory(path: str = ".", *, sandbox: SandboxConfig) -> DirectoryListing:
    """List a folder's files and subfolders (protected names hidden)."""
    resolved = sandbox.resolve(path)
    if resolved.is_file():
        raise ToolError(f"{path!r} is a file, not a folder. Use read_file to read it.")
    if not resolved.is_dir():
        raise _not_found(path, resolved, sandbox)
    items = _visible_entries(resolved, sandbox)
    entries = [
        DirectoryEntry(name=p.name, kind="folder")
        if p.is_dir()
        else DirectoryEntry(name=p.name, kind="file", size_bytes=p.stat().st_size)
        for p in items[: sandbox.max_entries]
    ]
    return DirectoryListing(
        path=sandbox.display(resolved),
        entries=entries,
        truncated=len(items) > sandbox.max_entries,
    )


def count_lines(path: str, *, sandbox: SandboxConfig) -> LineCount:
    """Count the lines of a text file without returning its contents."""
    resolved = _open_text_file(path, sandbox)
    try:
        with resolved.open(encoding="utf-8") as f:
            lines = sum(1 for _ in f)
    except UnicodeDecodeError:
        raise ToolError(
            f"{path!r} is not a UTF-8 text file (binary?). count_lines only reads text."
        ) from None
    return LineCount(path=sandbox.display(resolved), lines=lines)
