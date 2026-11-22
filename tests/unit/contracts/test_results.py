"""Tests for the AgentResult output contract."""

import pytest
from pydantic import ValidationError

from task_operator.contracts import AgentResult


def test_answer_and_confidence_are_required():
    """The model must provide both an answer and a confidence."""
    assert AgentResult.model_validate({"answer": "42", "confidence": 1}).answer == "42"
    with pytest.raises(ValidationError):
        AgentResult.model_validate({"answer": "42"})


@pytest.mark.parametrize("confidence", [-0.1, 1.5, 95])
def test_confidence_must_be_between_0_and_1(confidence):
    """Confidence is a 0..1 number - not a percentage, not out of range."""
    with pytest.raises(ValidationError):
        AgentResult.model_validate({"answer": "x", "confidence": confidence})


@pytest.mark.parametrize("claim", ["tools_used", "cities_analyzed", "mood"])
def test_model_cannot_add_fields(claim):
    """Extra fields are an error, not silently dropped. In particular the model
    can't claim which tools it used: the shell records that itself."""
    with pytest.raises(ValidationError):
        AgentResult.model_validate({"answer": "x", "confidence": 0.5, claim: []})
