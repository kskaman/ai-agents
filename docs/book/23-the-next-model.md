# Chapter 23: What changes with the next model?

*Book chapter 26 · PDF pages 423–434*

Catch an unsupported answer even when it happens to be right.

**Practice**  `python try_prices.py` · [Get the files](README.md#practice-files)

Suppose tomorrow's model can read the whole bakery project in one request and almost always fills out the right form. Which pieces of your agent would you remove?

You could test whether you still need a separate ranking call. You could try a larger briefing. You would still need to know which files the user allowed you to share, which version the model saw, whether it actually checked every item and what happened when the connection dropped.

## Run a final experiment

Return to the price comparison from Chapter 1. A costs 400 pence for one loaf. B costs 600 pence for two. A fluent answer might recommend A because 400 is smaller than 600. We'll let a model choose which prices to look up, then check its claim against observations collected by the shell.

Save this with the Chapter 5 files. It has no paid calls. The first pretend model gets a correct-looking answer for the wrong reason. The second reads both offers but compares the wrong numbers. The third succeeds.

```python
# try_prices.py
from fractions import Fraction
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from agent import run_agent
from pretend import PretendModel, asks
from tools import Tool, Toolbox, ToolError


class Lookup(BaseModel):
    model_config = ConfigDict(extra="forbid")
    shop: Literal["A", "B"]


class Offer(BaseModel):
    pence: int = Field(ge=0, strict=True)
    loaves: int = Field(gt=0, strict=True)


class Choice(BaseModel):
    winner: Literal["A", "B", "tie", "unknown"]


def compare(model, offers):
    seen = {}

    def lookup(shop):
        if shop not in offers:
            raise ToolError("Price unavailable")
        offer = Offer.model_validate(offers[shop])
        seen[shop] = offer
        return offer.model_dump_json()

    tools = Toolbox([Tool("price", "Look up a shop's price and pack size", Lookup, lookup)])
    choice = run_agent("Which shop is cheaper per loaf?", model, tools, Choice, max_rounds=3)
    if set(seen) != {"A", "B"}:
        return "unknown"
    a, b = [Fraction(seen[key].pence, seen[key].loaves) for key in ("A", "B")]
    actual = "tie" if a == b else ("A" if a < b else "B")
    if choice.winner != actual:
        return "needs correction"
    return actual


def reader(winner):
    return PretendModel(
        [asks("a", "price", shop="A"), asks("b", "price", shop="B")],
        [asks("c", "submit_result", winner=winner)],
    )


offers = {"A": {"pence": 400, "loaves": 1}, "B": {"pence": 600, "loaves": 2}}
guess = PretendModel([asks("g", "submit_result", winner="B")])
assert compare(guess, offers) == "unknown"
assert compare(reader("A"), offers) == "needs correction"
assert compare(reader("B"), offers) == "B"
assert compare(reader("B"), {"A": offers["A"]}) == "unknown"
assert compare(reader("tie"), {**offers, "B": {"pence": 800, "loaves": 2}}) == "tie"
print("Five comparisons checked.")
```

Run `python try_prices.py`. Find the first “Accepted” in the trace. The model guessed B correctly, and its form was valid. The outer program still reported unknown because the model had observed neither price. Follow the second example. Both lookups succeeded, but comparing pack prices gave the wrong winner. The third example has both evidence and the correct conclusion.

The `seen` dictionary belongs to a single comparison. Only a successful tool result can add an offer. A missing shop, malformed price or zero-sized pack cannot become a bargain by accident. `Fraction` compares unit prices without rounding partial pennies. Both offers must use the same currency and equivalent products. That assumption belongs in a real product catalogue.

## Now simplify it

For two known shops the shell can fetch both prices and compute the answer itself. We used the agent to expose three different errors. In a real shopping assistant, keep the model where the problem is ambiguous, such as interpreting “enough rolls for everyone, with a few extra”. Ask how many people and what “extra” means. Once the numbers and units are clear, use code for arithmetic.

Try one change at a time.

1. Give B zero loaves. Predict a tool validation error and an unknown comparison. Check the trace.
2. Give A a free sample of one loaf. Predict A as the winner. Zero price and zero quantity have different meanings.
3. Replace the reader with a different decision policy. Keep the evidence check unchanged. Record correct answers, unsupported guesses, unknowns and calls separately.

A stronger model might reduce wrong comparisons. A larger context might reduce the number of lookups. Neither experiment tells you whether permissions, price freshness or restart behavior are correct. Test those separately.

## A checklist for the next interesting demo

* **Name the layer.** Is the change in the model, the tools, memory, scheduling or the user interface?
* **State what it replaces.** Count saved calls, setup and maintenance alongside new dependencies.
* **Predict a failure.** A longer context can include more irrelevant text. A faster worker can spend the allowance sooner. Add a test for that failure.
* **Compare on familiar cases.** Use the same easy, misleading, missing-data and interruption cases. Keep a few unseen examples for a final check.
* **Keep a way back.** Save the working configuration and decide what result would make you restore it.

## Build one of your own

Pick a small job you already know how to check. A useful first project is a read-only helper that answers questions about your study notes and cites the section it used. Write five questions with known answers and two whose answers are absent. Require an exact supporting passage, preserve file and section names in code and allow “I couldn't find it.” A real quote can still be irrelevant, so review whether it actually answers the question.

Start with one loop and a small tool menu. Add memory when you can name a fact worth carrying forward. Add a separate checker when you can show what it catches. Add a scheduler only when you know how a missed run will reach you.

You have finished the course when you can explain one successful run and one failed run from evidence, point to the rule that stopped an unsupported claim, and show a test that would catch the same mistake tomorrow.

---

[← Chapter 22: Choosing a framework](22-choosing-a-framework.md) · [Study guide](README.md)
