"""Tests for the file tools (read_file, list_directory, count_lines)."""

import pytest

from task_operator.tools import SandboxConfig, ToolError
from task_operator.tools.files import count_lines, list_directory, read_file


@pytest.fixture
def sandbox(tmp_path):
    """A small project: two files, a subfolder, a secret, and a binary file."""
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("line 1\nline 2\nline 3\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("x" * 50, encoding="utf-8")
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=secret\n", encoding="utf-8")
    (tmp_path / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\n\xff\xfe\x00")
    return SandboxConfig(allowed_dirs=(tmp_path,), max_file_chars=30)


def test_read_file_returns_contents(sandbox):
    """A short file comes back whole, with its project-relative path."""
    result = read_file("src/app.py", sandbox=sandbox)
    assert result.path == "src/app.py"
    assert result.content == "line 1\nline 2\nline 3\n"
    assert result.truncated is False


def test_read_file_truncates_long_files_and_says_so(sandbox):
    """A file over max_file_chars is cut, marked truncated, and still reports
    its full size, so the model knows it saw only part of it."""
    result = read_file("README.md", sandbox=sandbox)
    assert result.content == "x" * 30
    assert result.truncated is True
    assert result.size_bytes == 50


def test_missing_file_error_lists_the_folder(sandbox):
    """'File not found' tells the model what the folder does contain, so it
    can correct the path instead of guessing (an error written for the model)."""
    with pytest.raises(ToolError) as info:
        read_file("src/main.py", sandbox=sandbox)
    message = str(info.value)
    assert "file not found: 'src/main.py'" in message
    assert "The folder 'src' contains: app.py" in message


def test_missing_file_error_hides_secrets(sandbox):
    """The folder listing in an error never mentions protected files."""
    with pytest.raises(ToolError) as info:
        read_file("nope.txt", sandbox=sandbox)
    assert ".env" not in str(info.value).split("contains:")[1]


def test_read_file_refuses_folders_and_binary_files(sandbox):
    """A folder points the model to list_directory; a binary file is refused."""
    with pytest.raises(ToolError, match="list_directory"):
        read_file("src", sandbox=sandbox)
    with pytest.raises(ToolError, match="not a UTF-8 text file"):
        read_file("logo.png", sandbox=sandbox)


def test_read_file_cannot_read_secrets(sandbox):
    """The sandbox check runs first: .env is refused even though it exists."""
    with pytest.raises(ToolError, match="protected"):
        read_file(".env", sandbox=sandbox)


def test_list_directory_shows_folders_first_and_hides_secrets(sandbox):
    """Entries are folders first, then files by name, with sizes; .env is hidden."""
    listing = list_directory(".", sandbox=sandbox)
    assert [(e.name, e.kind) for e in listing.entries] == [
        ("src", "folder"), ("logo.png", "file"), ("README.md", "file"),
    ]
    assert listing.entries[2].size_bytes == 50
    assert listing.truncated is False


def test_list_directory_caps_entries(tmp_path):
    """A huge folder is cut to max_entries and marked truncated."""
    for i in range(5):
        (tmp_path / f"f{i}.txt").write_text("", encoding="utf-8")
    listing = list_directory(".", sandbox=SandboxConfig(allowed_dirs=(tmp_path,), max_entries=3))
    assert len(listing.entries) == 3
    assert listing.truncated is True


def test_list_directory_on_a_file_points_to_read_file(sandbox):
    with pytest.raises(ToolError, match="read_file"):
        list_directory("README.md", sandbox=sandbox)


def test_count_lines(sandbox):
    """count_lines counts without returning the contents."""
    assert count_lines("src/app.py", sandbox=sandbox).lines == 3


def test_count_lines_outside_sandbox_is_denied(sandbox, tmp_path):
    with pytest.raises(ToolError, match="outside"):
        count_lines(str(tmp_path.parent / "elsewhere.py"), sandbox=sandbox)
