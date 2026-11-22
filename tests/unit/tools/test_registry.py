import pytest

from task_operator.tools import (
    TOOL_ARGS,
    TOOL_FUNCTIONS,
    TOOLS,
    CalculationResult,
    ToolRun,
    execute_tool,
)


def test_every_schema_has_an_implementation():
    """Every tool the model is told about has a Python function and an args
    model behind it, and there are no functions without a description."""
    assert {t["name"] for t in TOOLS} == set(TOOL_FUNCTIONS) == set(TOOL_ARGS)


def test_schemas_come_from_the_args_models():
    """Each tool's input_schema is generated from its Pydantic args model, so
    what the model is told and what the shell checks can't drift apart."""
    for tool in TOOLS:
        schema = tool["input_schema"]
        assert schema["type"] == "object"
        assert set(schema["properties"]) == set(TOOL_ARGS[tool["name"]].model_fields)
        assert "title" not in schema


def test_execute_tool_returns_a_typed_run():
    """The dispatcher runs the named tool and records the call: the typed
    result, and the JSON the model will observe."""
    run = execute_tool("calculate", {"expression": "2 + 2"})
    assert run == ToolRun("calculate", {"expression": "2 + 2"},
                          output=CalculationResult(expression="2 + 2", result=4))
    assert run.is_error is False
    assert run.content == '{"expression":"2 + 2","result":4}'


def test_execute_tool_turns_exceptions_into_errors():
    """A tool that crashes (divide by zero) is recorded as an "Error: ..."
    observation instead of crashing the loop."""
    run = execute_tool("calculate", {"expression": "1 / 0"})
    assert run.is_error is True
    assert run.output is None
    assert run.content.startswith("Error: ZeroDivisionError")


def test_execute_tool_unknown_tool():
    """Asking for a tool that doesn't exist returns a clear error."""
    assert execute_tool("launch_rockets", {}).content == "Error: unknown tool 'launch_rockets'."


def test_execute_tool_bad_arguments():
    """Calling a tool with the wrong argument name is caught by validation
    and returns an error naming the problem."""
    content = execute_tool("get_weather", {"town": "Tokyo"}).content
    assert content.startswith("Error: invalid arguments for get_weather:")
    assert "city: Field required" in content


@pytest.mark.parametrize(
    ("name", "tool_input", "problem"),
    [
        ("calculate", {"expression": ""}, "at least 1 character"),
        ("calculate", {"expression": "1+" * 101}, "at most 200 characters"),
        ("calculate", {"expression": "import os; os.system('ls')"}, "should match pattern"),
        ("get_weather", {"city": ""}, "at least 1 character"),
        ("get_weather", {"city": "x" * 101}, "at most 100 characters"),
    ],
)
def test_invalid_arguments_never_reach_the_tool(monkeypatch, name, tool_input, problem):
    """Validation before execution: arguments that break the contract are
    rejected with Pydantic's reason, and the tool function never runs."""
    calls = []
    monkeypatch.setitem(TOOL_FUNCTIONS, name, lambda **kw: calls.append(kw))
    run = execute_tool(name, tool_input)
    assert run.is_error is True
    assert run.content.startswith(f"Error: invalid arguments for {name}:")
    assert problem in run.content
    assert calls == []
