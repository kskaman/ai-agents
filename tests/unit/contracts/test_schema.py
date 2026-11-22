"""Tests for turning Pydantic models into tool schemas and error feedback."""

import json

import pytest
from pydantic import BaseModel, Field, ValidationError

from task_operator.contracts import (
    SUBMIT_TOOL_NAME,
    AgentResult,
    build_submit_tool,
    format_errors,
    input_schema,
)


class Stop(BaseModel):
    """A stop on a trip."""

    city: str
    nights: int = Field(ge=1)


class Trip(BaseModel):
    """A contract with a nested model, so Pydantic emits $defs."""

    name: str
    stops: list[Stop]
    first: Stop | None = None


def test_schema_inlines_defs_and_drops_titles():
    """The generated schema is self-contained: no $defs/$ref and no Pydantic
    titles anywhere, so the API gets one plain JSON object."""
    assert "$defs" in json.dumps(Trip.model_json_schema())  # Pydantic's raw output
    text = json.dumps(input_schema(Trip))
    assert "$defs" not in text
    assert "$ref" not in text
    assert '"title"' not in text


def test_schema_keeps_nested_fields_and_constraints():
    """Inlining keeps what matters: the nested model's fields and limits, and
    which fields are required."""
    schema = input_schema(Trip)
    stop = schema["properties"]["stops"]["items"]
    assert set(stop["required"]) == {"city", "nights"}
    assert stop["properties"]["nights"]["minimum"] == 1
    assert set(schema["required"]) == {"name", "stops"}


def test_agent_result_schema_has_confidence_bounds():
    """The final-answer contract tells the model confidence is 0..1."""
    schema = input_schema(AgentResult)
    assert schema["properties"]["confidence"]["minimum"] == 0
    assert schema["properties"]["confidence"]["maximum"] == 1
    assert set(schema["required"]) == {"answer", "confidence"}


def test_a_field_named_title_is_kept():
    """Only Pydantic's string labels are stripped, not a real field that
    happens to be called "title"."""

    class Book(BaseModel):
        title: str

    assert "title" in input_schema(Book)["properties"]


def test_submit_tool_wraps_the_contract():
    """build_submit_tool names the tool submit_result, tells the model it must
    use it, and uses the contract's schema as input_schema."""
    tool = build_submit_tool(AgentResult)
    assert tool["name"] == SUBMIT_TOOL_NAME == "submit_result"
    assert "must call this tool" in tool["description"]
    assert tool["input_schema"] == input_schema(AgentResult)


def test_format_errors_names_each_bad_field():
    """Validation errors become one short line per field, so the model can
    see exactly what to fix."""
    with pytest.raises(ValidationError) as info:
        AgentResult.model_validate({"confidence": 7})
    message = format_errors(info.value)
    assert "answer: Field required" in message
    assert "confidence: Input should be less than or equal to 1" in message
