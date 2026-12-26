# Chapter 3: The agent loop

*Book chapter 5 · PDF pages 59–76*

Trace one request from question to observation.

**Practice**  `python try_loop.py` → `python try_stuck.py` · [Get the files](README.md#practice-files)

How would you answer this without a computer? "What's the temperature in Tokyo, in Celsius?"

You would think, "I need the temperature first." You'd look it up and find 71°F. Then you'd think, "That's Fahrenheit, so I have to convert it." You'd do the sum and get about 21.7. Then you'd answer.

You thought, did something, looked at what happened, and thought again. We can describe one turn of an agent in three parts.

1. **Reason:** decide what to do next.
2. **Act:** use a tool.
3. **Observe:** read the result.

Then it goes round again until it can answer. People call this a **ReAct loop**, from *reason* and *act*. In this chapter we'll write one.

![A loop: the model reasons and either requests a tool, whose result returns to the model, or gives an answer. After too many rounds the shell stops it.](images/ch03-agent-loop.svg)

## First, a model to practise with

We'll use a model interface that returns a list of **blocks**. A text block holds words. A `tool_use` block holds a request, such as "run `get_weather` with the city set to Tokyo". Our pretend model will reply in the same form, so that we can replace it later without touching the loop.

```python
# pretend.py
from types import SimpleNamespace


def says(text):
    return SimpleNamespace(type="text", text=text)


def asks(call_id, tool_name, **input):
    return SimpleNamespace(type="tool_use", id=call_id, name=tool_name, input=input)


class PretendModel:
    """Gives replies written in advance, one per call."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.notes_received = []

    def __call__(self, messages, tools):
        self.notes_received.append(len(messages))
        return self.replies.pop(0)
```

There's no intelligence here at all. `PretendModel` hands back the next reply on its list, and also counts how many messages it was sent. We'll need that count shortly.

### Read the Python before the loop

`SimpleNamespace` is a small object with named attributes. After `block = asks("a", "get_weather", city="Tokyo")`, try printing `block.name` and `block.input`. You get `get_weather` and `{"city": "Tokyo"}`. The first argument is an ID for this request, even if another call later uses the same tool.

`*replies` gathers several arguments into one sequence. `pop(0)` removes the next scripted reply. A class with `__call__` lets you write `model(messages, tools)` as if the object were a function. That's why we can later swap in a live function, a recorder or a meter. The reverse trick, `function(**inputs)`, turns dictionary entries into named arguments. For example, `get_weather(**{"city": "Tokyo"})` means `get_weather(city="Tokyo")`.

## The loop

```python
# agent.py
def run_agent(question, model, tools, max_rounds=10):
    messages = [{"role": "user", "content": question}]

    for round_number in range(1, max_rounds + 1):
        print(f"--- Round {round_number} ---")
        reply = model(messages, tools)
        messages.append({"role": "assistant", "content": reply})

        # Display any explanation in the reply.
        for block in reply:
            if block.type == "text":
                print("Reason: ", block.text)

        requests = [block for block in reply if block.type == "tool_use"]
        if not requests:
            return reply[-1].text  # no tool wanted, so this is the answer

        # Act and observe: run each tool, then send all the results back.
        results = []
        for request in requests:
            print("Act:    ", request.name, request.input)
            output = tools[request.name](**request.input)
            print("Observe:", output)
            results.append(
                {"type": "tool_result", "tool_use_id": request.id, "content": str(output)}
            )
        messages.append({"role": "user", "content": results})

    raise RuntimeError(f"No answer after {max_rounds} rounds.")
```

That's an agent. Let's run it, then take it apart.

```python
# try_loop.py
from agent import run_agent
from pretend import PretendModel, asks, says


def get_weather(city):
    return {"Tokyo": "71°F, clear"}[city]


def to_celsius(fahrenheit):
    return round((fahrenheit - 32) * 5 / 9, 1)


tools = {"get_weather": get_weather, "to_celsius": to_celsius}

model = PretendModel(
    [says("I need the temperature first."), asks("call_1", "get_weather", city="Tokyo")],
    [says("That's Fahrenheit. I'll convert it."), asks("call_2", "to_celsius", fahrenheit=71)],
    [says("It is 21.7°C and clear in Tokyo.")],
)

answer = run_agent("How warm is Tokyo, in Celsius?", model, tools)
print("ANSWER: ", answer)
print("Messages sent each round:", model.notes_received)
```

```text
--- Round 1 ---
Reason:  I need the temperature first.
Act:     get_weather {'city': 'Tokyo'}
Observe: 71°F, clear
--- Round 2 ---
Reason:  That's Fahrenheit. I'll convert it.
Act:     to_celsius {'fahrenheit': 71}
Observe: 21.7
--- Round 3 ---
Reason:  It is 21.7°C and clear in Tokyo.
ANSWER:  It is 21.7°C and clear in Tokyo.
Messages sent each round: [1, 3, 5]
```

## Taking it apart

**The messages list is the agent's memory.** The person in the room forgets everything between notes, so each round we send the whole conversation again. The last line of output shows it: one message, then three, then five. The first call saw only the question. By the third, the model could see its own two requests and both results.

**The tool runs in our code.** Find the line `tools[request.name](**request.input)`. The model wrote a name and some inputs, and our program did the rest. Take `get_weather` out of the dictionary and no reply can bring it back.

**Every request gets its result, matched by `id`.** A model may ask for two tools in one reply. We run both and send the results together, each labelled with the request it answers. The real API rejects a conversation in which a request was left unanswered.

**The loop has a limit.** Suppose the model gets stuck asking the same thing for ever:

```python
# try_stuck.py
from agent import run_agent
from pretend import PretendModel, asks

stuck = PretendModel(*[[asks(f"call_{n}", "wait")] for n in range(100)])

try:
    run_agent("Are we there yet?", stuck, {"wait": lambda: "not yet"}, max_rounds=2)
except RuntimeError as error:
    print("STOPPED:", error)
```

```text
--- Round 1 ---
Act:     wait {}
Observe: not yet
--- Round 2 ---
Act:     wait {}
Observe: not yet
STOPPED: No answer after 2 rounds.
```

With a real model, each of those rounds costs money. The model might decide to stop by itself. The `for` loop makes sure of it.

## What the memory costs

Sending everything again has a price, and we can work it out.

Say every round adds 1,000 tokens to the conversation. (A token is a piece of a word, and the unit you pay for.) Round 1 sends 1,000 tokens, round 2 sends 2,000, and round 10 sends 10,000. The total for ten rounds is

1,000 × (1 + 2 + 3 + … + 10) = 1,000 × 55 = 55,000 tokens.

To add the numbers quickly, pair them from the ends. 1 + 10 is 11, and so is 2 + 9. There are five such pairs, which makes 55. In general, *n* rounds cost *n*(*n* + 1)/2 times one round's worth, so doubling the number of rounds makes the total nearly four times as large.

Services can charge less for text they have seen recently, but the model still has to find what matters in an ever longer pile. Keep this sum in mind for Chapter 6, where we do something about it.

## Read the trace

“Reason” in our printout means visible text the model supplied. It can be absent, inaccurate or written after the choice was made. The trace shows the actions our program actually handled. It doesn't expose a model's private reasoning.

### Break the example on purpose

In `try_loop.py`, change only the weather reading to 50°F. Run it again. The answer still says 21.7°C. Find the **first** wrong line. The observation is fine, but the next request still passes 71. The pretend model ignores its inputs. It tests the plumbing while leaving the quality of decisions untested.

Let's make one decision depend on a real observation. Replace the `model = PretendModel(...)` block in that file with this function and remove the final print of `model.notes_received`.

```python
def model(messages, tools):
    if len(messages) == 1:
        return [asks("a", "get_weather", city="Tokyo")]
    result = messages[-1]["content"][0]
    if result["tool_use_id"] == "a":
        number, unit, _ = result["content"].partition("°F")
        if not unit:
            return [says("I need a Fahrenheit reading.")]
        return [asks("b", "to_celsius", fahrenheit=float(number))]
    return [says(f'Tokyo is {result["content"]}°C.')]
```

At 50°F expect 10.0°C. Restore 71°F and expect 21.7°C. This is a small rule-based policy, a function that chooses the next action from what it has seen. It understands only our exact weather format. A result like “about 50°F” breaks `float`. That is a reason to give tools a predictable return format too.

### Count the right thing

| Before the call | New information the model can use | Messages |
| --- | --- | --- |
| 1 | Question | 1 |
| 2 | Request `a` and its weather result | 3 |
| 3 | Request `b` and its conversion result | 5 |

Two independent lookups could share a round. A conversion that needs a lookup's result must wait. Set `max_rounds=2` and the conversion still runs, but the loop never asks for the final sentence. A cap on model calls doesn't cap the number of tools inside a reply or the seconds spent waiting for one tool. For a live service, budget those separately.

### Debug one decision at a time

It's tempting to remove those `print` lines once the loop works. Keep a way to turn them on. When an agent gives a wrong answer, the trace shows you whether it chose the wrong tool, or the tool returned something wrong, or the result was right and the model misread it. Each has a different cure, and from the final answer alone you couldn't tell which one you need.

## See it full size: Task Operator

Open `task_operator/agent/react_loop.py` and you'll recognise the shape at once.

```python
# From task_operator/agent/react_loop.py
for iteration in range(1, max_iterations + 1):
    ...
    response = think(client, messages, tools)
    ...
    messages.append({"role": "assistant", "content": response.content})
```

It allows 10 rounds unless you change `TASK_OPERATOR_MAX_ITERATIONS`. The `print` lines are controlled by `TASK_OPERATOR_VERBOSE`. That setting once had no effect, because the function's own default always won. A test that turned it off and looked for silence would have caught the mistake on the first day, and now there is one.

## Try it

1. Add a tool called `count_letters` and script a pretend model that uses it.
2. Make one reply ask for *two* tools at once. How many messages does the next round receive?
3. Ask for a city that isn't in the dictionary. What happens to your program?

<details>
<summary>What you should find</summary>

1. You need one function, one dictionary entry and one more scripted reply. The loop doesn't change.
2. Still two more than the round before: one assistant message holding both requests, and one user message holding both results.
3. It crashes with a `KeyError`. One bad tool call has ended the whole conversation. We'll fix that in Chapter 5.

</details>

---

[← Chapter 2: The shell and the core](02-the-shell-and-the-core.md) · [Study guide](README.md) · [Chapter 4: Answers a program can use →](04-contracts.md)
