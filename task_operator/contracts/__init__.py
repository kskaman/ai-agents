"""CONTRACTS: the agent's final-answer contract and the schema helpers that
turn any Pydantic model into a tool schema. (Each tool's own args and result
models live next to the tool in tools/.)"""

from task_operator.contracts.results import AgentResult
from task_operator.contracts.schema import (
    SUBMIT_TOOL_NAME,
    build_submit_tool,
    format_errors,
    input_schema,
)

__all__ = [
    "SUBMIT_TOOL_NAME",
    "AgentResult",
    "build_submit_tool",
    "format_errors",
    "input_schema",
]
