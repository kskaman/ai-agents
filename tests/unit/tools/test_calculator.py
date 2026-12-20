import pytest

from task_operator.tools import ToolError
from task_operator.tools.calculator import CalculationResult, calculate


def test_calculate_basic_arithmetic():
    """A normal math expression returns a typed result with the same value
    Python would give, plus the expression it evaluated."""
    result = calculate("(71 - 32) * 5 / 9")
    assert result == CalculationResult(expression="(71 - 32) * 5 / 9", result=(71 - 32) * 5 / 9)


def test_calculate_keeps_whole_numbers_as_int():
    """6 * 7 comes back as 42, not 42.0, so the model sees exact integers."""
    assert calculate("6 * 7").model_dump_json() == '{"expression":"6 * 7","result":42}'


@pytest.mark.parametrize("expr", ["__import__('os')", "abs(-1)", "1; 2", ""])
def test_calculate_rejects_non_arithmetic(expr):
    """Anything that isn't plain arithmetic (code, function calls, empty input)
    is refused before it ever reaches eval()."""
    with pytest.raises(ToolError):
        calculate(expr)


def test_calculate_rejects_exponentiation():
    """`**` is blocked so the model can't hang the program with a huge power."""
    with pytest.raises(ToolError, match=r"\*\*"):
        calculate("9**9**9")
