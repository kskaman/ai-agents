# Chapter 4: Answers a program can use

*Book chapter 6 · PDF pages 79–96*

Reject a bad answer and ask for a correction.

**Practice**  `python try_contract.py` → `python fan.py` → `python try_repair.py` · [Get the files](README.md#practice-files)

Our agent said, "It is 21.7°C and clear in Tokyo." A person can use that. Now suppose you want your program to turn on a fan when the temperature passes 25. Which part of the sentence is the temperature?

You could search the text for a number. That works until the model writes "between 21 and 22", or "about twenty-two degrees", or begins with "In 2026, …". Each repair you make invites the next surprise.

The people who design tax forms solved this long ago. They don't ask you to write a letter about your income. They give you a form with boxes, and if you leave a box empty, they send it back.

## A form with boxes

In Python, we can describe the form with Pydantic.

```python
# contracts.py
from pydantic import BaseModel, ConfigDict, Field


class Answer(BaseModel):
    """The final answer to the user's question."""

    model_config = ConfigDict(extra="forbid")

    answer: str = Field(description="The complete answer, in plain words")
    confidence: float = Field(ge=0, le=1, description="From 0 (a guess) to 1 (certain)")


def explain(error):
    """Turn a validation error into one line the model can act on."""
    problems = []
    for problem in error.errors():
        box = ".".join(str(part) for part in problem["loc"]) or "input"
        problems.append(f"{box}: {problem['msg']}")
    return "; ".join(problems)
```

A description like this is called a **contract**. It says which boxes exist, what kind of thing goes in each, and what counts as sensible. `ge=0, le=1` means at least 0 and at most 1. `extra="forbid"` means that nobody may add boxes of their own.

Let's hand it some of the things a model might send.

```python
# try_contract.py
from contracts import Answer, explain
from pydantic import ValidationError

attempts = [
    {"answer": "21.7°C", "confidence": 0.9},
    {"answer": "21.7°C", "confidence": "high"},
    {"answer": "21.7°C", "confidence": 90},
    {"answer": "21.7°C"},
    {"answer": "21.7°C", "confidence": 0.9, "mood": "sunny"},
]

for attempt in attempts:
    try:
        print("OK      ", Answer.model_validate(attempt))
    except ValidationError as error:
        print("REJECTED", explain(error))
```

```text
OK       answer='21.7°C' confidence=0.9
REJECTED confidence: Input should be a valid number, unable to parse string as a number
REJECTED confidence: Input should be less than or equal to 1
REJECTED confidence: Field required
REJECTED mood: Extra inputs are not permitted
```

Read the messages. Each one names the box and says what's wrong with it. They will be useful in a moment.

### Finish the fan example

Our `Answer` form still hides the temperature inside a sentence. A program controlling a fan needs a **number in a known unit**. Start with the decision and work backwards to the data it requires. This example only prints a decision.

```python
# fan.py
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError

class Reading(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    city: str = Field(min_length=1)
    unit: Literal["C"]
    value: float = Field(allow_inf_nan=False)

for value, unit in [(25, "C"), (25.1, "C"), ("26", "C"), (77, "F")]:
    try:
        reading = Reading(city="Tokyo", value=value, unit=unit)
        print("on" if reading.value > 25 else "off")
    except ValidationError:
        print("check reading")
```

Run `python fan.py`. Expect `off`, `on`, then two requests to check the reading. Exactly 25 is a boundary case. A numeric string fails here because strict mode is on. The first form above uses Pydantic's ordinary conversions. A Fahrenheit value needs conversion before it enters this form.

Now try `(77, "C")`. It passes. Did we prove the temperature was 77°C? To catch a wrong label, compare with the original sensor reading, city and time. A confidence of 0.9 is the model's own estimate. Only many checked answers can tell you whether nine out of ten such claims tend to be right.

## Why not just fix it ourselves?

The third attempt said 90 where we wanted a number from 0 to 1. Surely it meant 0.9? We could divide by 100.

Then one day the model sends 5. Is that 5%, or five out of ten, or five stars? Our helpful code turns it into 0.05 and carries on. Nothing crashes and nobody notices, and a wrong number is now in the system looking like all the right ones.

So follow a stricter rule. The answer fits the contract, or it is an error. The book that inspired this guide calls the rule **parse or die**.

### From text to a checked object

The book calls this **structured output**. Separate three questions that are easy to blur together.

1. Can I parse the text? JSON is a text format for objects, lists, numbers and a few other values. A friendly introduction before an object can stop a JSON parser.
2. Does the parsed object match the schema? A dictionary with a confidence of 90 parses perfectly but fails our range check.
3. Is the claim supported by evidence? A form can be valid and still describe the wrong city.

Try `Answer.model_validate_json('{"answer":"Clear","confidence":0.9}')` when starting from JSON text. Use `model_validate` for a Python dictionary. To see the instructions a tool-capable model will receive, print `Answer.model_json_schema()`. To save one accepted answer as text, call `result.model_dump_json()` on the returned object. A schema describes the possible answers. A saved result is one particular answer.

## Send the form back

Rejecting a bad answer doesn't mean giving up. The model that wrote it is still there, and we have an exact description of the problem. So do what the tax office does and send it back with a note.

![The model submits an answer. If it fits the contract, the program receives it. If it doesn't, the errors go back to the model, which tries again.](images/ch04-contract-loop.svg)

How do we get a model to fill in a form at all? Models already know how to call tools, and a tool call is a form: a name, and labelled inputs. So we offer one extra tool, `submit_result`, whose inputs are the boxes of our contract. It does nothing. When the model "calls" it, we take the inputs as the answer.

Replace `agent.py` with this version. The loop is the same, but it ends differently.

```python
# agent.py
from contracts import explain
from pydantic import ValidationError


def run_agent(question, model, tools, contract, max_rounds=10):
    messages = [{"role": "user", "content": question}]

    for round_number in range(1, max_rounds + 1):
        reply = model(messages, tools)
        messages.append({"role": "assistant", "content": reply})

        requests = [block for block in reply if block.type == "tool_use"]
        if not requests:
            messages.append({"role": "user", "content": "Please answer by calling submit_result."})
            continue

        results = []
        answer = None
        mixed = len(requests) > 1 and any(r.name == "submit_result" for r in requests)
        for request in requests:
            if mixed:
                results.append({
                    "type": "tool_result", "tool_use_id": request.id,
                    "content": "Nothing ran. Send submit_result alone.", "is_error": True,
                })
                continue
            print(f"Round {round_number}: {request.name} {request.input}")
            failed = False
            if request.name == "submit_result":
                try:
                    answer = contract.model_validate(request.input)
                    text = "Accepted."
                except ValidationError as error:
                    text = f"Error: {explain(error)}. Fix this and submit again."
                    failed = True
            else:
                text = str(tools[request.name](**request.input))
            print("        ", text)
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": request.id,
                    "content": text,
                    "is_error": failed,
                }
            )
        messages.append({"role": "user", "content": results})

        if answer is not None:
            return answer

    raise RuntimeError(f"No valid answer after {max_rounds} rounds.")
```

Why check `mixed` before running anything? Imagine a single reply asking for a reading and submitting an answer. The model couldn't have seen that reading yet. We reject the entire batch, reply to every call ID and allow another round. This also prevents two competing final submissions from silently overwriting each other.

The schema is the description of the form. A service may support generating directly against a schema, or you can describe a submission tool as we do here. Either way, check what arrives before using it. Our pretend model already knows the form because we wrote its replies. In Chapter 5 we send the actual description with every call.

Now give it a model that makes a mistake.

```python
# try_repair.py
from agent import run_agent
from contracts import Answer
from pretend import PretendModel, asks, says

model = PretendModel(
    [says("It's 21.7°C in Tokyo!")],
    [asks("call_1", "submit_result", answer="21.7°C in Tokyo", confidence=90)],
    [asks("call_2", "submit_result", answer="21.7°C in Tokyo", confidence=0.9)],
)

result = run_agent("How warm is Tokyo?", model, {}, Answer)
print("Confidence plus 0.05 is", round(result.confidence + 0.05, 2))
```

```text
Round 2: submit_result {'answer': '21.7°C in Tokyo', 'confidence': 90}
         Error: confidence: Input should be less than or equal to 1. Fix this and submit again.
Round 3: submit_result {'answer': '21.7°C in Tokyo', 'confidence': 0.9}
         Accepted.
Confidence plus 0.05 is 0.95
```

In round 1 the model chatted, so we asked it to use the form. In round 2 it filled in a box wrongly and we told it which one. In round 3 it got through. On the last line we did arithmetic on the answer without checking anything first, because `run_agent` can't return an `Answer` that breaks the contract. If the rounds run out, you get an exception.

## What a contract can't do

A contract checks the form of an answer. It can't tell whether the answer is true. `{"answer": "Tokyo is on the Moon", "confidence": 1}` fills in every box correctly.

You can protect yourself a little by choosing the boxes carefully. Suppose we added one called `tools_used`. The model would fill it in, and it might list a tool it never called. But our own loop knows exactly which tools ran! **Never ask the model for a fact your program already has.** Ask it only for what it alone can supply.

And make boxes compulsory unless there's a real reason not to. If every box may be left empty, an empty form is valid, and you have learned nothing by checking it.

## See it full size: Task Operator

`AgentResult` in `contracts/results.py` has the same two boxes, `answer` and `confidence`. The loop returns it along with its own list of every tool call, so when the chat prints "tools: get_weather, calculate", that line comes from the record and not from the model.

## Try it

1. Add a box `sources`, a list that must contain at least one item. (Look up `min_length`.) What error does an empty list give?
2. Send `"0.9"`, in quotes, as the confidence. Is it accepted? Do you want it to be?
3. Could a contract refuse an answer with confidence above 0.8 and no sources?

<details>
<summary>What you should find</summary>

1. "List should have at least 1 item after validation, not 0".
2. It is accepted and becomes the number 0.9. Pydantic converts strings that are plainly numbers. If you'd rather it didn't, add `strict=True` to that field.
3. Yes. Look up Pydantic's `model_validator`, which checks several boxes against each other.

</details>

---

[← Chapter 3: The agent loop](03-the-agent-loop.md) · [Study guide](README.md) · [Chapter 5: Tools, and how to hand them over safely →](05-tools.md)
