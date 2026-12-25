"""Tests for the agent loop. The model is faked, so no network or API key."""

import pytest
from pydantic import BaseModel

from task_operator.agent import NoValidResultError, react_loop
from task_operator.agent.react_loop import ACCEPTED, REDIRECT
from task_operator.config import get_config
from task_operator.contracts import AgentResult
from task_operator.tools import CityWeather, LineCount, SandboxConfig, create_registry
from tests.unit.fakes import (
    FakeClient,
    response,
    submit,
    submit_block,
    text_block,
    tool_use_block,
)


def test_loop_returns_validated_result():
    """If the model submits a valid answer straight away, the loop returns it
    as an AgentResult after a single API call."""
    client = FakeClient([submit("Hello!", confidence=1)])
    run = react_loop("hi", verbose=False, client=client)
    assert isinstance(run.output, AgentResult)
    assert run.output.answer == "Hello!"
    assert run.output.confidence == 1
    assert run.tool_runs == []
    assert len(client.calls) == 1


def test_submit_tool_is_offered_with_the_other_tools():
    """Every request carries the normal tools plus submit_result."""
    client = FakeClient([submit()])
    react_loop("hi", verbose=False, client=client)
    names = [t["name"] for t in client.calls[0]["tools"]]
    assert names == [
        "calculate", "get_weather", "count_characters",
        "read_file", "list_directory", "count_lines", "shell_command", "submit_result",
    ]


def test_accepted_submit_is_answered_so_history_stays_valid():
    """Even a successful submit_result gets a tool_result, so the history never
    ends on an unanswered tool call (the next chat turn would be rejected)."""
    history = []
    react_loop("hi", verbose=False, client=FakeClient([submit(id_="s1")]), history=history)
    assert [m["role"] for m in history] == ["user", "assistant", "user"]
    assert history[-1]["content"] == [
        {"type": "tool_result", "tool_use_id": "s1", "content": ACCEPTED, "is_error": False}
    ]


def test_loop_runs_tool_and_feeds_result_back():
    """One full Reason -> Act -> Observe cycle: the model asks for a tool, the
    loop runs it, and the next request carries the result back, linked to
    the original tool call by its id."""
    client = FakeClient(
        [
            response("tool_use", tool_use_block("t1", "calculate", {"expression": "6 * 7"})),
            submit("The answer is 42."),
        ]
    )
    run = react_loop("6*7?", verbose=False, client=client)
    assert run.output.answer == "The answer is 42."
    assert run.tools_used == ["calculate"]

    second_request = client.calls[1]["messages"]
    assert [m["role"] for m in second_request] == ["user", "assistant", "user"]
    [tool_result] = second_request[2]["content"]
    assert tool_result == {
        "type": "tool_result",
        "tool_use_id": "t1",
        "content": '{"expression":"6 * 7","result":42}',
        "is_error": False,
    }


def test_loop_returns_parallel_tool_results_in_one_message():
    """When the model asks for two tools at once, both results go back together
    in a single message, in the same order."""
    client = FakeClient(
        [
            response(
                "tool_use",
                tool_use_block("a", "get_weather", {"city": "Tokyo"}),
                tool_use_block("b", "count_characters", {"text": "Tokyo"}),
            ),
            submit(),
        ]
    )
    react_loop("q", verbose=False, client=client)
    results = client.calls[1]["messages"][2]["content"]
    assert [r["tool_use_id"] for r in results] == ["a", "b"]


def test_loop_marks_tool_errors():
    """A tool that fails is sent back to the model flagged as an error
    (is_error=True), so the model knows the call didn't work."""
    client = FakeClient(
        [
            response("tool_use", tool_use_block("t1", "calculate", {"expression": "1/0"})),
            submit("Cannot divide by zero."),
        ]
    )
    react_loop("1/0?", verbose=False, client=client)
    [tool_result] = client.calls[1]["messages"][2]["content"]
    assert tool_result["is_error"] is True


def test_invalid_submit_is_sent_back_for_a_fix():
    """Parse or die, with a retry: a submit that breaks the contract
    (confidence 95) goes back to the model as an is_error tool_result naming
    the bad field, and the corrected submit is what the loop returns."""
    client = FakeClient(
        [
            response("tool_use", submit_block("s1", "Sunny.", confidence=95)),
            response("tool_use", submit_block("s2", "Sunny.", confidence=0.95)),
        ]
    )
    run = react_loop("weather?", verbose=False, client=client)
    assert run.output.confidence == 0.95

    [feedback] = client.calls[1]["messages"][-1]["content"]
    assert feedback["tool_use_id"] == "s1"
    assert feedback["is_error"] is True
    assert "confidence: Input should be less than or equal to 1" in feedback["content"]


def test_plain_text_answer_is_redirected_to_submit():
    """If the model answers in free text instead of calling submit_result,
    the loop tells it to use the tool and keeps going."""
    client = FakeClient([response("end_turn", text_block("It's 42.")), submit("42")])
    run = react_loop("6*7?", verbose=False, client=client)
    assert run.output.answer == "42"
    assert client.calls[1]["messages"][-1] == {"role": "user", "content": REDIRECT}


def test_loop_raises_at_max_iterations():
    """The safety valve: a model that never submits a valid result is cut off
    after max_iterations with an exception - never a quiet partial answer."""
    looping = [response("tool_use", tool_use_block(f"t{i}", "count_characters", {"text": "x"}))
               for i in range(5)]
    client = FakeClient(looping)
    with pytest.raises(NoValidResultError, match="after 2 iterations"):
        react_loop("loop forever", max_iterations=2, verbose=False, client=client)
    assert len(client.calls) == 2


def test_loop_reads_max_iterations_from_config(monkeypatch):
    """Without an explicit max_iterations, the loop uses the value from config
    (TASK_OPERATOR_MAX_ITERATIONS)."""
    monkeypatch.setenv("TASK_OPERATOR_MAX_ITERATIONS", "3")
    get_config.cache_clear()
    looping = [response("tool_use", tool_use_block(f"t{i}", "count_characters", {"text": "x"}))
               for i in range(5)]
    client = FakeClient(looping)
    with pytest.raises(NoValidResultError):
        react_loop("loop forever", verbose=False, client=client)
    assert len(client.calls) == 3


def test_loop_with_history_remembers_earlier_turns():
    """Passing the same history list to two calls makes the second request
    include the first question, the submit and its tool_result. (The new
    question follows that tool_result as another user message; the API
    combines consecutive user messages into one turn.)"""
    client = FakeClient([submit("It's 71°F in Tokyo.", id_="s1"), submit("About 21.7°C.", id_="s2")])
    history = []
    react_loop("Weather in Tokyo?", verbose=False, client=client, history=history)
    react_loop("In Celsius?", verbose=False, client=client, history=history)

    second_request = client.calls[1]["messages"]
    assert [m["role"] for m in second_request] == ["user", "assistant", "user", "user"]
    assert second_request[0]["content"] == "Weather in Tokyo?"
    assert second_request[3]["content"] == "In Celsius?"
    assert len(history) == 6  # per turn: question, submit, tool_result


def test_loop_raises_on_refusal():
    """If the model declines the request, the loop raises instead of returning."""
    client = FakeClient([response("refusal")])
    with pytest.raises(NoValidResultError, match="declined"):
        react_loop("x", verbose=False, client=client)


def test_custom_output_model():
    """The contract is pluggable: pass any Pydantic model as output_model and
    the submit tool, validation and return type all follow it."""

    class Verdict(BaseModel):
        """A yes/no verdict."""

        approved: bool

    client = FakeClient([response("tool_use", tool_use_block("s1", "submit_result", {"approved": True}))])
    run = react_loop("ok?", verbose=False, client=client, output_model=Verdict)
    assert run.output == Verdict(approved=True)
    submit_tool = client.calls[0]["tools"][-1]
    assert list(submit_tool["input_schema"]["properties"]) == ["approved"]


def test_facts_come_from_the_tool_runs_not_the_model():
    """What the agent did is the shell's record: tools_used lists only tools
    that returned a result (a failed call doesn't count, repeats appear once),
    and outputs() hands back the typed results, e.g. the cities looked up."""
    client = FakeClient(
        [
            response(
                "tool_use",
                tool_use_block("a", "get_weather", {"city": "Tokyo"}),
                tool_use_block("b", "get_weather", {"city": "London"}),
                tool_use_block("c", "calculate", {"expression": "1/0"}),
            ),
            submit("Tokyo is warmer."),
        ]
    )
    run = react_loop("Tokyo or London?", verbose=False, client=client)
    assert [r.name for r in run.tool_runs] == ["get_weather", "get_weather", "calculate"]
    assert run.tools_used == ["get_weather"]
    assert [c.city for c in run.outputs(CityWeather)] == ["Tokyo", "London"]
    assert run.outputs(CityWeather)[1].is_raining is True


def test_model_cannot_claim_tools_it_did_not_run():
    """If the model tries to report tools_used itself, the contract rejects
    the submit and tells it to fix the fields."""
    client = FakeClient(
        [
            response("tool_use", submit_block("s1", tools_used=["get_weather"])),
            submit(id_="s2"),
        ]
    )
    run = react_loop("hi", verbose=False, client=client)
    [feedback] = client.calls[1]["messages"][-1]["content"]
    assert feedback["is_error"] is True
    assert "tools_used: Extra inputs are not permitted" in feedback["content"]
    assert run.tools_used == []


def test_tags_limit_which_tools_are_offered_and_run():
    """With tags=["math"], the model is only told about calculate, and a call
    to another tool is refused even though it exists - least privilege."""
    client = FakeClient(
        [
            response("tool_use", tool_use_block("t1", "get_weather", {"city": "Tokyo"})),
            submit(),
        ]
    )
    run = react_loop("weather?", verbose=False, client=client, tags=["math"])
    assert [t["name"] for t in client.calls[0]["tools"]] == ["calculate", "submit_result"]
    [refused] = client.calls[1]["messages"][-1]["content"]
    assert refused["is_error"] is True
    assert refused["content"] == "Error: unknown tool 'get_weather'. Available tools: calculate."
    assert run.tools_used == []


def test_loop_uses_the_registry_it_is_given(tmp_path):
    """The tool set is the shell's choice: pass a registry (here with a
    sandbox in a temp folder) and the loop runs tools from it."""
    (tmp_path / "notes.txt").write_text("a\nb\n", encoding="utf-8")
    registry = create_registry(SandboxConfig(allowed_dirs=(tmp_path,)))
    client = FakeClient(
        [
            response("tool_use", tool_use_block("t1", "count_lines", {"path": "notes.txt"})),
            submit("2 lines"),
        ]
    )
    run = react_loop("lines?", verbose=False, client=client, registry=registry)
    assert run.outputs(LineCount) == [LineCount(path="notes.txt", lines=2)]


@pytest.mark.parametrize(("setting", "printed"), [("true", True), ("false", False)])
def test_loop_reads_verbose_from_config(monkeypatch, capsys, setting, printed):
    """Without an explicit verbose argument, TASK_OPERATOR_VERBOSE decides
    whether the steps are printed."""
    monkeypatch.setenv("TASK_OPERATOR_VERBOSE", setting)
    get_config.cache_clear()
    react_loop("hi", client=FakeClient([submit()]))
    assert ("--- Iteration 1 ---" in capsys.readouterr().out) is printed
