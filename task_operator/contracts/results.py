"""Output contracts: the shape the model's final answer must have (Ch 6).

Only what the model alone can provide lives here. Facts about the turn
(which tools ran, what they returned) are recorded by the shell as ToolRuns,
so the model can't claim tools or data it never used.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class AgentResult(BaseModel):
    """The structured output contract for the agent's final answer."""

    model_config = ConfigDict(extra="forbid")

    answer: str = Field(description="The complete answer to the user's question")
    confidence: float = Field(
        ge=0,
        le=1,
        description="Confidence in the answer, from 0 (no confidence) to 1 (certain)",
    )
