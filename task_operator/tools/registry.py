"""The tool registry (Ch 7): every tool is registered once, in one place.

A Tool knows its name, description, args model, function and tags, and builds
its own API schema. A ToolRegistry hands out schemas, narrows itself to the
tools with certain tags, and runs calls: validate first, then execute, never
raise. Which tools exist is decided in catalog.py.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from task_operator.contracts import SUBMIT_TOOL_NAME, format_errors, input_schema


class ToolError(Exception):
    """An expected failure inside a tool. The message goes to the model as-is,
    so write it for the model: what went wrong and how to recover."""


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
            return self.error
        return self.output.model_dump_json()


@dataclass(frozen=True)
class Tool:
    """Everything about one tool, in one object."""

    name: str
    description: str  # a prompt for the model, not a comment for developers
    args_model: type[BaseModel]
    func: Callable[..., BaseModel]
    tags: frozenset[str] = frozenset()

    def to_api_schema(self) -> dict:
        """The tool definition sent to the API, generated from the args model."""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": input_schema(self.args_model),
        }

    def run(self, tool_input: dict) -> ToolRun:
        """Validate the arguments, then call the function. Never raises."""
        # Validation before execution: bad input never reaches the function.
        try:
            args = self.args_model.model_validate(tool_input)
        except ValidationError as e:
            return self._failed(tool_input, f"invalid arguments for {self.name}: {format_errors(e)}")
        try:
            output = self.func(**args.model_dump())
        except ToolError as e:
            return self._failed(tool_input, str(e))
        except Exception as e:  # noqa: BLE001 - every failure becomes an observation
            return self._failed(tool_input, f"{type(e).__name__}: {e}")
        if not isinstance(output, BaseModel):
            return self._failed(
                tool_input,
                f"{self.name} returned {type(output).__name__} instead of a result. "
                "This is a bug in the tool, so calling it again won't help.",
            )
        return ToolRun(self.name, tool_input, output=output)

    def _failed(self, tool_input: dict, message: str) -> ToolRun:
        return ToolRun(self.name, tool_input, error=f"Error: {message}")


class ToolRegistry:
    """The tools one agent may use, by name."""

    def __init__(self, tools: Iterable[Tool] = ()) -> None:
        self._tools: dict[str, Tool] = {}
        for tool in tools:
            self._add(tool)

    def register(
        self,
        name: str,
        description: str,
        args_model: type[BaseModel],
        func: Callable[..., BaseModel],
        tags: Iterable[str] = (),
    ) -> None:
        """Register a tool in one call: schema, validation and dispatch follow."""
        self._add(Tool(name, description, args_model, func, frozenset(tags)))

    def _add(self, tool: Tool) -> None:
        if tool.name == SUBMIT_TOOL_NAME:
            raise ValueError(f"{SUBMIT_TOOL_NAME!r} is reserved for the agent's final answer.")
        if tool.name in self._tools:
            raise ValueError(f"Tool {tool.name!r} is already registered.")
        self._tools[tool.name] = tool

    def subset(self, tags: Iterable[str]) -> ToolRegistry:
        """Only the tools carrying at least one of `tags`. Least privilege: a
        task gets the tools it needs, and calls to anything else are refused."""
        wanted = set(tags)
        return ToolRegistry(tool for tool in self._tools.values() if tool.tags & wanted)

    def api_schemas(self) -> list[dict]:
        """Tool definitions for the API."""
        return [tool.to_api_schema() for tool in self._tools.values()]

    def execute(self, name: str, tool_input: dict) -> ToolRun:
        """Run a tool by name. A tool this registry doesn't hold is an error,
        even if it exists elsewhere. That is how tag filtering is enforced."""
        tool = self._tools.get(name)
        if tool is None:
            available = ", ".join(self._tools) or "none"
            return ToolRun(
                name, tool_input, error=f"Error: unknown tool {name!r}. Available tools: {available}."
            )
        return tool.run(tool_input)
