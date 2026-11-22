"""Tool: text utilities."""

from pydantic import BaseModel, ConfigDict, Field

from task_operator.contracts import input_schema


class CountArgs(BaseModel):
    """Arguments for count_characters."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(description="The text to count.")


class CharacterCount(BaseModel):
    """What count_characters returns."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    characters: int = Field(ge=0, description="Number of characters, spaces included")


def count_characters(text: str) -> CharacterCount:
    """Count the characters in a string."""
    return CharacterCount(characters=len(text))


SCHEMA = {
    "name": "count_characters",
    "description": "Count the number of characters in a piece of text, including spaces.",
    "input_schema": input_schema(CountArgs),
}
