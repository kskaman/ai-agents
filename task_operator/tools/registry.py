"""The tool registry: which tools the agent may use, and how a call is run.

To add a tool: create a module with a function that returns a Pydantic result
model, an args model and a SCHEMA built from it, then add one
(SCHEMA, args model, function) entry below.
"""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from task_operator.contracts import format_errors
from task_operator.tools import calculator, text, weather

_REGISTERED = [
    (calculator.SCHEMA, calculator.CalculateArgs, calculator.calculate),
    (weather.SCHEMA, weather.WeatherArgs, weather.get_weather),
    (text.SCHEMA, text.CountArgs, text.count_characters),
]

# What the model is told about (sent with every request).
TOOLS = [schema for schema, _, _ in _REGISTERED]

# How each tool's arguments are checked, and what runs once they pass.
TOOL_ARGS = {schema["name"]: args for schema, args, _ in _REGISTERED}
TOOL_FUNCTIONS = {schema["name"]: func for schema, _, func in _REGISTERED}


@dataclass(frozen=True)
class ToolRun:
    """The shell's record of one tool call: what was asked, and either the
    typed result or the error. Facts about a turn come from these records,
    never from what the model says it did."""

    name: str
    input: dict
    output: BaseModel | None = None
    error: str | None = None

    @property
    def is_error(self) -> bool:
        return self.error is not None

    @property
    def content(self) -> str:
        """What the model observes: the typed result as JSON, or the error."""
        if self.output is None:
            return self.error or "Error: the tool returned nothing."
        return self.output.model_dump_json()


def execute_tool(name: str, tool_input: dict) -> ToolRun:
    """Validate the arguments, then dispatch the call. Never raises: a failure
    is recorded as an "Error: ..." message the model can observe and act on."""
    func = TOOL_FUNCTIONS.get(name)
    if func is None:
        return ToolRun(name, tool_input, error=f"Error: unknown tool {name!r}.")
    # Validation before execution: bad input never reaches the function.
    try:
        args = TOOL_ARGS[name].model_validate(tool_input)
    except ValidationError as e:
        return ToolRun(name, tool_input, error=f"Error: invalid arguments for {name}: {format_errors(e)}")
    try:
        return ToolRun(name, tool_input, output=func(**args.model_dump()))
    except Exception as e:  # noqa: BLE001 - every failure becomes an observation
        return ToolRun(name, tool_input, error=f"Error: {type(e).__name__}: {e}")
