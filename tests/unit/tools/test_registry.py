"""Tests for Tool and ToolRegistry: one registration, then schema, validation
and dispatch all follow from it."""

import pytest
from pydantic import BaseModel

from task_operator.tools import Tool, ToolError, ToolRegistry, ToolRun


class EchoArgs(BaseModel):
    text: str


class Echo(BaseModel):
    text: str


def echo(text: str) -> Echo:
    return Echo(text=text)


def make_registry():
    """A small registry with tools in different tag groups."""
    registry = ToolRegistry()
    registry.register("echo", "Echo text back.", EchoArgs, echo, tags=["text"])
    registry.register("shout", "Echo in capitals.", EchoArgs,
                      lambda text: Echo(text=text.upper()), tags=["text", "loud"])
    registry.register("files", "Pretend file tool.", EchoArgs, echo, tags=["filesystem"])
    return registry


def test_tool_builds_its_own_api_schema():
    """A Tool generates its API definition from its args model: name and
    description as registered, input_schema from Pydantic."""
    tool = Tool("echo", "Echo text back.", EchoArgs, echo)
    assert tool.to_api_schema() == {
        "name": "echo",
        "description": "Echo text back.",
        "input_schema": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
    }


def test_execute_returns_a_typed_run():
    """The registry runs the named tool and records the call: the typed
    result, and the JSON the model will observe."""
    run = make_registry().execute("echo", {"text": "hi"})
    assert run == ToolRun("echo", {"text": "hi"}, output=Echo(text="hi"))
    assert run.is_error is False
    assert run.content == '{"text":"hi"}'


def test_invalid_arguments_never_reach_the_function():
    """Validation before execution: bad arguments are rejected with
    Pydantic's reason, and the function never runs."""
    calls = []
    registry = ToolRegistry([Tool("spy", "Spy.", EchoArgs, lambda **kw: calls.append(kw))])
    run = registry.execute("spy", {"txt": "typo"})
    assert run.content.startswith("Error: invalid arguments for spy:")
    assert "text: Field required" in run.content
    assert calls == []


def test_tool_error_message_goes_to_the_model_as_is():
    """A ToolError is an expected failure written for the model, so it is
    passed on without an exception-type prefix."""

    def picky(text):
        raise ToolError("try a shorter text")

    run = ToolRegistry([Tool("picky", "Picky.", EchoArgs, picky)]).execute("picky", {"text": "x"})
    assert run.content == "Error: try a shorter text"


def test_unexpected_crash_shows_the_exception_type():
    """Any other exception still becomes an observation, with its type."""

    def broken(text):
        raise ZeroDivisionError("division by zero")

    run = ToolRegistry([Tool("broken", "Broken.", EchoArgs, broken)]).execute("broken", {"text": "x"})
    assert run.is_error is True
    assert run.output is None
    assert run.content == "Error: ZeroDivisionError: division by zero"


@pytest.mark.parametrize("bad", [None, "just text"])
def test_a_tool_without_a_typed_result_is_an_error(bad):
    """A tool that forgets to return its result model is marked as failed, so
    the model isn't told that a broken call succeeded."""
    registry = ToolRegistry([Tool("broken", "Broken.", EchoArgs, lambda text: bad)])
    run = registry.execute("broken", {"text": "hi"})
    assert run.is_error is True
    assert run.output is None
    assert run.content.startswith("Error: broken returned")


def test_unknown_tool_lists_the_available_ones():
    """Asking for a tool the registry doesn't hold returns a clear error
    that tells the model what it can use instead."""
    run = make_registry().execute("launch_rockets", {})
    assert run.content == "Error: unknown tool 'launch_rockets'. Available tools: echo, shout, files."


def test_subset_filters_by_tag():
    """subset(tags) keeps only tools with at least one of the tags; the full
    registry offers every tool."""
    registry = make_registry()
    assert [s["name"] for s in registry.api_schemas()] == ["echo", "shout", "files"]
    assert [s["name"] for s in registry.subset(["text"]).api_schemas()] == ["echo", "shout"]
    assert [s["name"] for s in registry.subset(["loud", "filesystem"]).api_schemas()] == ["shout", "files"]


def test_subset_refuses_tools_outside_it():
    """Least privilege is enforced when running, not just when describing:
    a subset can't execute a tool it doesn't contain."""
    text_only = make_registry().subset(["text"])
    assert text_only.execute("files", {"text": "x"}).content.startswith("Error: unknown tool 'files'")


def test_duplicate_and_reserved_names_are_rejected():
    """A name can be registered once, and submit_result is reserved for the
    agent's final answer."""
    registry = make_registry()
    with pytest.raises(ValueError, match="already registered"):
        registry.register("echo", "Again.", EchoArgs, echo)
    with pytest.raises(ValueError, match="reserved"):
        registry.register("submit_result", "Nope.", EchoArgs, echo)
