"""Which tools the agent has: one register() call per tool (Ch 7).

The descriptions are prompts. Each one says what the tool returns, when to use
it, when NOT to use it, and its limits - the model reads them like any other
part of the prompt, so they decide which tool it picks.

To add a tool: write its args model, result model and function in a module,
then add one registry.register(...) call here.
"""

from __future__ import annotations

from functools import partial

from task_operator.tools import calculator, files, shell, text, weather
from task_operator.tools.registry import ToolRegistry
from task_operator.tools.sandbox import SandboxConfig


def create_registry(sandbox: SandboxConfig | None = None) -> ToolRegistry:
    """Build the full tool registry. File tools are bound to `sandbox`
    (default: from config, i.e. the project folder)."""
    sandbox = sandbox or SandboxConfig.from_config()
    registry = ToolRegistry()

    registry.register(
        name="calculate",
        description=(
            "Evaluate an arithmetic expression and return its exact value as JSON "
            "{expression, result}. Supports + - * / % and parentheses with integers and "
            "decimals. Use this for any arithmetic instead of working it out yourself, "
            "including unit conversions such as °F to °C. Do not use it for exponents "
            "(** is rejected), functions like sqrt, or anything that isn't plain arithmetic."
        ),
        args_model=calculator.CalculateArgs,
        func=calculator.calculate,
        tags=["math"],
    )
    registry.register(
        name="get_weather",
        description=(
            "Look up the current weather for one city. Returns JSON {city, temperature_f, "
            "conditions, is_raining}. This is demo data: the only known cities are "
            f"{', '.join(weather.KNOWN_CITIES)}; any other city returns an error. "
            "Call it once per city; to compare cities, call it for each one in the same turn. "
            "Do not use it for forecasts or past weather."
        ),
        args_model=weather.WeatherArgs,
        func=weather.get_weather,
        tags=["weather"],
    )
    registry.register(
        name="count_characters",
        description=(
            "Count the characters in a piece of text you already have, spaces and "
            "punctuation included. Returns JSON {characters}. Use it instead of counting "
            "by eye. Do not use it for files: use count_lines or read_file instead."
        ),
        args_model=text.CountArgs,
        func=text.count_characters,
        tags=["text"],
    )
    registry.register(
        name="read_file",
        description=(
            "Read a text file and return JSON {path, size_bytes, truncated, content}. "
            f"Long files are cut to the first {sandbox.max_file_chars} characters and "
            "marked truncated: true. Use this to look inside a file whose path you know; "
            "if you don't know the path, call list_directory first. Do not use it for "
            "folders or binary files (images, archives), or just to count lines "
            f"(use count_lines). {sandbox.describe()}"
        ),
        args_model=files.ReadFileArgs,
        func=partial(files.read_file, sandbox=sandbox),
        tags=["filesystem", "read"],
    )
    registry.register(
        name="list_directory",
        description=(
            "List the files and folders in a folder. Returns JSON {path, entries: "
            "[{name, kind, size_bytes}], truncated}, folders first. Use this to find out "
            "which files exist before reading them, or to compare file sizes. It is not "
            f"recursive: list subfolders separately. {sandbox.describe()}"
        ),
        args_model=files.ListDirectoryArgs,
        func=partial(files.list_directory, sandbox=sandbox),
        tags=["filesystem", "read"],
    )
    registry.register(
        name="count_lines",
        description=(
            "Count the lines in a text file without reading it into the conversation. "
            "Returns JSON {path, lines}. Use this for 'how many lines' questions, "
            "especially for large files, instead of read_file. Works on one file per call. "
            f"{sandbox.describe()}"
        ),
        args_model=files.CountLinesArgs,
        func=partial(files.count_lines, sandbox=sandbox),
        tags=["filesystem", "read"],
    )
    registry.register(
        name="shell_command",
        description=(
            "Run one read-only git command in the project folder and return JSON "
            "{command, output, truncated}. Use this for questions about the repository: "
            "recent commits, changed files, tracked files. Only these commands work: "
            f"{shell.describe_commands()}. Pipes, redirects and chaining (| > ; &&) do not "
            "work. Do not use it to read, list or count files: use read_file, "
            f"list_directory or count_lines. Output is cut to {sandbox.max_file_chars} "
            f"characters and stopped after {shell.TIMEOUT_SECONDS} seconds."
        ),
        args_model=shell.ShellArgs,
        func=partial(shell.shell_command, sandbox=sandbox),
        tags=["shell"],
    )
    return registry
