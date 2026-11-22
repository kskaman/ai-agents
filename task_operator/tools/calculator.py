"""Tool: basic arithmetic."""

from pydantic import BaseModel, ConfigDict, Field

from task_operator.contracts import input_schema

_ALLOWED = set("0123456789+-*/().% ")


class CalculateArgs(BaseModel):
    """Arguments for calculate. Checked before eval() ever sees the input."""

    model_config = ConfigDict(extra="forbid")

    expression: str = Field(
        min_length=1,
        max_length=200,
        pattern=r"^[0-9+\-*/().% ]+$",
        description="The expression to evaluate, e.g. '(71 - 32) * 5 / 9'.",
    )


class CalculationResult(BaseModel):
    """What calculate returns."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    expression: str = Field(description="The expression that was evaluated")
    result: int | float = Field(description="Its numeric value")


def calculate(expression: str) -> CalculationResult:
    """Evaluate a basic arithmetic expression."""
    if not expression or not set(expression) <= _ALLOWED:
        raise ValueError(
            f"Invalid characters in expression {expression!r}. "
            "Only digits, + - * / % ( ) . and spaces are allowed."
        )
    if "**" in expression:
        # 9**9**9 would hang the process; the shell decides what is safe to run.
        raise ValueError("Exponentiation (**) is not supported.")
    result = eval(expression, {"__builtins__": {}}, {})  # safe: input allowlisted above
    return CalculationResult(expression=expression, result=result)


SCHEMA = {
    "name": "calculate",
    "description": (
        "Evaluate an arithmetic expression and return the numeric result. "
        "Supports + - * / % and parentheses. Use this for any math instead "
        "of computing in your head."
    ),
    "input_schema": input_schema(CalculateArgs),
}
