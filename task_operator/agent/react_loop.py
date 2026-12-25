"""Chapters 5-7 - The Agent Loop: Reason, Act, Observe ... then submit a contract.

The *deterministic shell* (this loop) owns:
  - the iteration limit (safety valve)
  - which tools this task gets (a ToolRegistry, optionally filtered by tags)
  - tool execution and error handling
  - the message history
  - the output contract: the turn ends only on a *valid* submit_result call

The *probabilistic core* (brain.think) only decides what to think and which
tool to call next. Every call except submit_result runs through registry.execute().
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from pydantic import BaseModel, ValidationError

from task_operator.brain import new_client, think
from task_operator.config import get_config
from task_operator.contracts import SUBMIT_TOOL_NAME, AgentResult, build_submit_tool, format_errors
from task_operator.tools import ToolRegistry, ToolRun, create_registry

REDIRECT = (
    f"Plain-text answers are not accepted. Call the {SUBMIT_TOOL_NAME} tool "
    "to deliver your final answer."
)
ACCEPTED = "Result accepted."


class NoValidResultError(RuntimeError):
    """The model never produced output that passed the contract. The caller
    gets this exception, never a half-valid result."""


@dataclass
class AgentRun[T: BaseModel]:
    """One finished turn: the model's validated answer, plus the shell's own
    record of every tool call it ran. What the agent *did* comes from
    `tool_runs`, not from anything the model claims."""

    output: T
    tool_runs: list[ToolRun] = field(default_factory=list)

    @property
    def tools_used(self) -> list[str]:
        """Tools that returned a result this turn, in first-use order."""
        return list(dict.fromkeys(run.name for run in self.tool_runs if not run.is_error))

    def outputs[M: BaseModel](self, kind: type[M]) -> list[M]:
        """Every successful tool result of one type, e.g. outputs(CityWeather)."""
        return [run.output for run in self.tool_runs if isinstance(run.output, kind)]


def react_loop[T: BaseModel](
    task: str,
    max_iterations: int | None = None,
    verbose: bool | None = None,
    client=None,
    history: list | None = None,
    output_model: type[T] = AgentResult,
    registry: ToolRegistry | None = None,
    tags: Iterable[str] | None = None,
) -> AgentRun[T]:
    """Run the ReAct loop until the model submits a valid `output_model`.

    max_iterations and verbose come from config; pass them only to override
    (e.g. the book's max_iterations=2 boundary test). `client` is injectable
    so unit tests can pass a fake instead of calling the API.

    `history` is the conversation so far. When given, this turn is appended to
    it in place, so the next call remembers it (that's how chat works).

    `registry` is the tool set (default: create_registry()). `tags` narrows it
    to the tools this task needs; calls to any other tool are refused.

    Raises NoValidResultError on a refusal or when iterations run out.
    """
    config = get_config()
    if max_iterations is None:
        max_iterations = config["TASK_OPERATOR_MAX_ITERATIONS"]
    if verbose is None:
        verbose = config["TASK_OPERATOR_VERBOSE"]
    client = client or new_client()
    if registry is None:
        registry = create_registry()
    if tags is not None:
        registry = registry.subset(tags)  # least privilege: offer and run only these
    tools = [*registry.api_schemas(), build_submit_tool(output_model)]
    messages = history if history is not None else []
    messages.append({"role": "user", "content": task})
    tool_runs: list[ToolRun] = []

    for iteration in range(1, max_iterations + 1):
        if verbose:
            print(f"\n--- Iteration {iteration} ---")

        response = think(client, messages, tools)

        # Reason: show what the model was thinking.
        if verbose:
            for block in response.content:
                if block.type == "thinking" and block.thinking:
                    print(f"Thought: {block.thinking}")
                elif block.type == "text" and block.text.strip():
                    print(f"Thought: {block.text.strip()}")

        # Keep the full content (thinking + tool_use blocks), not just the text.
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "refusal":
            raise NoValidResultError("the model declined this request.")
        if response.stop_reason != "tool_use":
            # Free text instead of submit_result: send it back to use the tool.
            if verbose:
                print(f"Redirect: {REDIRECT}")
            messages.append({"role": "user", "content": REDIRECT})
            continue

        # Act + Observe: run every requested tool, return all results in ONE message.
        tool_results = []
        result = None
        for block in response.content:
            if block.type != "tool_use":
                continue
            if verbose:
                print(f"Action: {block.name}({block.input})")
            if block.name == SUBMIT_TOOL_NAME:
                try:
                    result = output_model.model_validate(block.input)
                    observation, is_error = ACCEPTED, False
                except ValidationError as e:
                    # The error goes back to the model, not to the application.
                    observation = (
                        f"Error: {SUBMIT_TOOL_NAME} rejected - {format_errors(e)}. "
                        f"Fix these fields and call {SUBMIT_TOOL_NAME} again."
                    )
                    is_error = True
            else:
                run = registry.execute(block.name, block.input)
                tool_runs.append(run)
                observation, is_error = run.content, run.is_error
            if verbose:
                print(f"Observation: {observation}")
            tool_results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": observation,
                    "is_error": is_error,
                }
            )
        # Always answer every tool_use, even on success, so history stays valid
        # for the next chat turn.
        messages.append({"role": "user", "content": tool_results})

        if result is not None:
            return AgentRun(output=result, tool_runs=tool_runs)

    raise NoValidResultError(
        f"no valid {output_model.__name__} after {max_iterations} iterations."
    )
