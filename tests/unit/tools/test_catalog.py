"""Tests for the default tool catalog: what is registered, and whether the
descriptions follow the book's rules (they are prompts)."""

import pytest

from task_operator.tools import SandboxConfig, create_registry


@pytest.fixture
def registry(tmp_path):
    return create_registry(SandboxConfig(allowed_dirs=(tmp_path,)))


def test_all_tools_are_registered_with_tags(registry):
    """Every tool is registered once, and every tool has at least one tag."""
    names = [s["name"] for s in registry.api_schemas()]
    assert names == [
        "calculate", "get_weather", "count_characters",
        "read_file", "list_directory", "count_lines", "shell_command",
    ]
    tagged = registry.subset(["math", "weather", "text", "filesystem", "shell"])
    assert tagged.api_schemas() == registry.api_schemas()


def test_tags_group_the_file_tools(registry):
    """The filesystem tag selects exactly the three file tools."""
    names = [s["name"] for s in registry.subset(["filesystem"]).api_schemas()]
    assert names == ["read_file", "list_directory", "count_lines"]


def test_descriptions_say_what_comes_back_and_stay_short(registry):
    """Rules 2 and 6: each description says what it returns (as JSON) and is
    under 200 words, since it is part of every prompt."""
    for schema in registry.api_schemas():
        description = schema["description"]
        assert "Returns" in description or "return" in description, schema["name"]
        assert "JSON" in description, schema["name"]
        assert len(description.split()) < 200, schema["name"]


def test_file_tools_describe_the_sandbox(registry, tmp_path):
    """The sandbox limits are in the descriptions, so the model knows which
    folders it may use before it tries."""
    for schema in registry.subset(["filesystem"]).api_schemas():
        assert str(tmp_path.resolve()) in schema["description"], schema["name"]
        assert ".env" in schema["description"], schema["name"]


def test_weather_description_lists_the_known_cities(registry):
    """The stub's limits are stated up front, so the model doesn't waste a
    call on a city that has no data."""
    [schema] = registry.subset(["weather"]).api_schemas()
    for city in ["San Francisco", "Tokyo", "London", "New York"]:
        assert city in schema["description"]


def test_every_parameter_is_described(registry):
    """Rule 5: every parameter has its own description for the model."""
    for schema in registry.api_schemas():
        for name, prop in schema["input_schema"]["properties"].items():
            assert prop.get("description"), f"{schema['name']}.{name}"


def test_default_sandbox_is_the_current_folder(monkeypatch, tmp_path):
    """Without TASK_OPERATOR_ALLOWED_DIRS, file tools are limited to the
    folder the agent was started in."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "hello.txt").write_text("hi\n", encoding="utf-8")
    run = create_registry().execute("count_lines", {"path": "hello.txt"})
    assert run.content == '{"path":"hello.txt","lines":1}'
