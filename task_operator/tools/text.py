"""Tool: text utilities."""

from pydantic import BaseModel, ConfigDict, Field


class CountArgs(BaseModel):
    """Arguments for count_characters."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(description="The exact text to count. Example: 'Building Agentic Systems'.")


class CharacterCount(BaseModel):
    """What count_characters returns."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    characters: int = Field(ge=0, description="Number of characters, spaces included")


def count_characters(text: str) -> CharacterCount:
    """Count the characters in a string."""
    return CharacterCount(characters=len(text))
