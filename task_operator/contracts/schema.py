"""Turn Pydantic models into tool schemas, and validation errors into feedback.

One Pydantic model is the single source of truth: the JSON schema the model
sees and the check the shell runs are generated from the same class, so they
can't drift apart.
"""

from __future__ import annotations

import inspect

from pydantic import BaseModel, ValidationError

SUBMIT_TOOL_NAME = "submit_result"


def input_schema(model: type[BaseModel]) -> dict:
    """JSON schema for a tool's `input_schema`, built from a Pydantic model.

    Strips Pydantic's metadata (titles, the class docstring) and inlines
    `$defs` references so the schema is one self-contained object.
    (Recursive models are not supported - none of ours are.)
    """
    raw = model.model_json_schema()
    defs = raw.pop("$defs", {})

    def clean(node):
        if isinstance(node, list):
            return [clean(item) for item in node]
        if not isinstance(node, dict):
            return node
        if "$ref" in node:
            target = defs[node["$ref"].rsplit("/", 1)[-1]]
            siblings = {k: v for k, v in node.items() if k != "$ref"}
            return {**clean(target), **clean(siblings)}
        # A *property* called "title" maps to a dict; only drop the string label.
        return {k: clean(v) for k, v in node.items() if not (k == "title" and isinstance(v, str))}

    schema = clean(raw)
    schema.pop("description", None)  # the docstring goes in the tool description instead
    return schema


def build_submit_tool(model: type[BaseModel]) -> dict:
    """The `submit_result` tool: how the model hands back its final answer
    as structured data matching `model`, instead of free text."""
    purpose = inspect.cleandoc(model.__doc__ or "")
    return {
        "name": SUBMIT_TOOL_NAME,
        "description": (
            "Deliver your final answer. You must call this tool to finish the task; "
            "plain-text answers are not accepted. "
            f"{purpose}"
        ).strip(),
        "input_schema": input_schema(model),
    }


def format_errors(error: ValidationError) -> str:
    """One short line per problem, e.g. "confidence: Input should be less than
    or equal to 1" - precise enough for the model to fix its own output."""
    lines = []
    for problem in error.errors():
        field = ".".join(str(part) for part in problem["loc"]) or "input"
        lines.append(f"{field}: {problem['msg']}")
    return "; ".join(lines)
