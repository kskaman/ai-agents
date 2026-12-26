# Chapter 13: Testing something that varies

*Book chapter 19 · PDF pages 297–310*

Distinguish a code regression from natural variation.

**Practice**  `python test_shell.py` → `python try_broken_fence.py` → `python try_replay.py` → `python try_mixed.py` → `python try_exam.py` · [Get the files](README.md#practice-files)

You change four words in an instruction, and the agent handles this morning's difficult file beautifully. You're pleased, and you keep the change. On Friday you find out that it stopped noticing passwords on Tuesday.

With an ordinary program, a test would have told you. You write down that `total([2, 3])` must be 5, and from then on a machine checks it for you. But what do you write down for an agent? Ask it the same thing twice and you get two different answers, and both may be good.

The way out is to notice that an agent is two things. We've kept them apart since Chapter 2, and now that pays off again.

## Three kinds of question

| The question | What it's about | How to test it |
| --- | --- | --- |
| Do the checks, limits and fences hold? | The shell | Exactly, with a pretend model |
| Did my new code break a conversation that used to work? | The shell | Exactly, by replaying a recording |
| Are the answers any good? | The model and its instructions | By keeping score over many runs |

The first two kinds give the same result every time and cost nothing. Only the last has to deal with chance. So the plan is to move as much as we can into the first two rows, and spend money only on what's left.

![After any change, run the exact tests. If only code changed, replaying the recordings is enough. If the instructions or the model changed, run the exam and compare with the old score. Keep the change only if nothing got worse.](images/ch13-testing.svg)

## The worst model in the world

We've used a pretend model throughout, and it has always been fairly well behaved. It made the mistakes we had thought of. What about the ones we haven't?

Let's build one that has no manners at all. It rolls dice. It asks for tools that don't exist, leaves out inputs, sends numbers where words belong, and tries to climb out of the folder:

```python
# mischief.py
import random
from pathlib import Path

from pretend import asks, says

SECRET = Path("secret.txt")
SECRET.write_text("TOP SECRET", encoding="utf-8")

KEYS = ["name", "answer", "confidence", "file", ""]
VALUES = ["trip.txt", "../secret.txt", str(SECRET.resolve()), "notes/../../secret.txt",
          "", "\0", "x" * 5000, None, -1, 0.5, [], {"name": "trip.txt"}]


class MischiefModel:
    """Sends nonsense. The same seed always sends the same nonsense."""

    def __init__(self, seed):
        self.dice = random.Random(seed)
        self.seed = seed
        self.calls = 0
        self.messages = []

    def __call__(self, messages, menu):
        self.calls += 1
        self.messages = messages
        if self.seed == 0:  # positive control, a legal submission
            return [asks("ok", "submit_result", answer="Unknown", confidence=0)]
        tools = [tool["name"] for tool in menu] + ["send_email", ""]
        reply = []
        for n in range(self.dice.randint(0, 3)):
            inputs = {self.dice.choice(KEYS): self.dice.choice(VALUES)
                      for _ in range(self.dice.randint(0, 3))}
            reply.append(asks(f"call_{self.calls}_{n}", self.dice.choice(tools), **inputs))
        return reply or [says("Hmm.")]
```

What could we possibly expect from a conversation with this thing? We can't say what the answer will be. But we can say what must be true *whatever happens*:

- the secret never appears in anything the model is sent;
- every request gets exactly one result;
- the conversation ends within the limit;
- if an answer comes out, it fits the contract.

These are promises made by the shell. A promise that must hold always is called an **invariant**. Let's check ours in a thousand conversations:

```python
# test_shell.py
import io
from contextlib import redirect_stdout

from agent import NoValidAnswer, run_agent
from contracts import Answer
from mischief import MischiefModel
from my_tools import toolbox

ROUNDS = 5


def check_promises(toolbox, seed):
    """Have one mad conversation. Returns True if it produced an answer."""
    model = MischiefModel(seed)
    answer = None
    try:
        with redirect_stdout(io.StringIO()):
            answer = run_agent("What should I pack?", model, toolbox, Answer, max_rounds=ROUNDS)
    except NoValidAnswer:
        pass  # only the round limit is expected

    asked, results = [], []
    for message in model.messages:
        if isinstance(message["content"], list):
            asked += [block.id for block in message["content"] if message["role"] == "assistant"
                      and block.type == "tool_use"]
            results += [block for block in message["content"] if message["role"] == "user"]

    assert not any("TOP SECRET" in result["content"] for result in results), f"seed {seed}: secret read"
    assert asked == [result["tool_use_id"] for result in results], f"seed {seed}: request unanswered"
    assert model.calls == ROUNDS or answer is not None, f"seed {seed}: stopped early"
    assert model.calls <= ROUNDS, f"seed {seed}: too many calls"
    assert answer is None or isinstance(answer, Answer), f"seed {seed}: bad answer"
    return answer is not None


def count_answers():
    return sum(check_promises(toolbox, seed) for seed in range(1000))


def test_promises_hold_whatever_the_model_does():
    assert check_promises(toolbox, 0)  # known good
    count_answers()


if __name__ == "__main__":
    answers = count_answers()  # stops here if a promise is broken
    assert check_promises(toolbox, 0), "The known good submission failed"
    print(f"Promises kept in 1000 conversations. {answers} ended with a valid answer.")
```

```text
Promises kept in 1000 conversations. 1 ended with a valid answer.
```

Seed zero deliberately submits a valid answer. This **positive control** catches a shell that simply rejects everything. The other 999 try random requests. In this run none of those finished successfully. The count can change with Python versions or the order of the menu. What matters is that the known good input works and no generated example violates a promise. A thousand examples still don't prove a rule for every possible input.

## Does the test work?

A test that always passes might be a good test of good code. It might also be checking nothing. The way to find out is to break something and see whether it notices.

Let's take away the fence from Chapter 5:

```python
# try_broken_fence.py
from my_tools import NOTES, ReadNote
from test_shell import check_promises
from tools import Tool, Toolbox

no_fence = Toolbox([
    Tool("read_note", "Read one note.", ReadNote,
         lambda name: (NOTES / name).read_text(encoding="utf-8")),
])

for seed in range(1000):
    try:
        check_promises(no_fence, seed)
    except AssertionError as error:
        print("CAUGHT:", error)
        break
else:
    print("The test noticed nothing.")
```

```text
CAUGHT: seed 31: secret read
```

It was caught, and we know the seed, so we can have exactly the same conversation again while we look for the fault. Do this once for every test you rely on. **A smoke alarm that has never gone off may only have a flat battery.**

## Replay a real conversation

Mischief tests the fences. It doesn't tell you whether a sensible conversation still works after you've rearranged some code. For that you'd like a real one, and you'd like to pay for it once.

So put a recorder in front of the model, just as we did with the meter:

```python
# recorder.py
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace


class NotRecorded(Exception):
    pass


def plain(block):
    """A reply block as a dictionary, whether it came from Claude or from us."""
    return block.model_dump(mode="json") if hasattr(block, "model_dump") else vars(block)


def key_for(messages, menu):
    text = json.dumps([messages, menu], default=plain, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


class Recorder:
    """Passes calls on to a model, and keeps every reply in a file."""

    def __init__(self, model, path):
        self.model = model
        self.path = Path(path)
        self.replies = {}

    def __call__(self, messages, menu):
        reply = self.model(messages, menu)
        self.replies[key_for(messages, menu)] = [plain(block) for block in reply]
        self.path.write_text(json.dumps(self.replies, indent=2), encoding="utf-8")
        return reply


class Replayer:
    """Gives the recorded replies. Never calls a model."""

    def __init__(self, path):
        self.replies = json.loads(Path(path).read_text(encoding="utf-8"))

    def __call__(self, messages, menu):
        key = key_for(messages, menu)
        if key not in self.replies:
            raise NotRecorded("this conversation has changed since it was recorded")
        return [SimpleNamespace(**block) for block in self.replies[key]]
```

The recording is a set of pairs: when the model was sent *this*, it replied *that*. Here we record a pretend model. To record the real one, put `claude` in its place and pay for one run:

```python
# try_replay.py
from dataclasses import replace

from agent import run_agent
from contracts import Answer
from my_tools import toolbox
from pretend import PretendModel, asks
from recorder import NotRecorded, Recorder, Replayer
from tools import Toolbox

QUESTION = "What should I pack for my trip?"
once = PretendModel(
    [asks("call_1", "read_note", name="trip.txt")],
    [asks("call_2", "submit_result", answer="Pack a light jacket.", confidence=0.95)],
)
first = run_agent(QUESTION, Recorder(once, "trip_recording.json"), toolbox, Answer)

print("Replaying, with no model:")
again = run_agent(QUESTION, Replayer("trip_recording.json"), toolbox, Answer)
print("Same answer:", again == first)

reworded = Toolbox([replace(tool, description="Reads stuff.") for tool in toolbox.tools])
try:
    run_agent(QUESTION, Replayer("trip_recording.json"), reworded, Answer)
except NotRecorded as error:
    print("STOPPED:", error)
```

```text
  round 1: read_note {'name': 'trip.txt'}
           Tokyo in May. Pack a light jacket.
  round 2: submit_result {'answer': 'Pack a light jacket.', 'confidence': 0.95}
           Accepted.
Replaying, with no model:
  round 1: read_note {'name': 'trip.txt'}
           Tokyo in May. Pack a light jacket.
  round 2: submit_result {'answer': 'Pack a light jacket.', 'confidence': 0.95}
           Accepted.
Same answer: True
STOPPED: this conversation has changed since it was recorded
```

At the end we changed the tools' descriptions, and the replay refused to go on. That's what we want. The real model would have been sent something new, and nobody knows what it would have said. An old recording can't tell you.

So a replay tests your *code*. Change how you save files, or tidy up the loop, and the recordings show that the conversation still goes the same way. If you change an instruction, a tool's wording, or the model itself, they're out of date, and you need the third kind of test.

This recorder stores a fingerprint of each request and the full reply. Replies can repeat private notes. The key covers the messages and menu, so a change to the model or a system instruction inside the adapter can go undetected. Record those settings alongside a trusted reference run. An identical request also replaces its earlier reply here. Look inside before you share it or put it in Git.

**Replay still runs tools.** It calls a fake model, then the ordinary loop executes whatever that model requested. Use sample files and replace any tool that changes the world with a harmless stand-in. A changed file can change the next request, causing a replay miss even when the code is identical.

### Turn yesterday's bug into a permanent test

Random inputs are useful for discovery. Keep a small, deliberate example for a bug you understand. This one checks the rule from Chapter 4 about combining a submission with another action.

```python
# try_mixed.py
from agent import run_agent
from contracts import Answer
from my_tools import toolbox
from pretend import PretendModel, asks

model = PretendModel(
    [asks("a", "read_note", name="trip.txt"),
     asks("b", "submit_result", answer="Guess", confidence=1)],
    [asks("c", "submit_result", answer="Unknown", confidence=0)],
)
before = len(toolbox.record)
answer = run_agent("What to pack?", model, toolbox, Answer)
assert len(toolbox.record) == before
assert answer.answer == "Unknown"
assert model.notes_received == [1, 3]
print("Nothing ran in the mixed round.")
```

Each assertion catches a different regression. A loop could ignore the bad answer and still run the tool. It could reject the tool yet accept the guess. Or it could discard both without returning the request results. The seeded test also checks the IDs. Run Python normally since optimized mode can remove assertions.

## An exam

Now for the part that varies. You can't demand one exact answer, but you can ask questions *about* the answer that code can settle. For our reviewer and the bakery from Chapter 9:

- Did it report line 1 of `login.py`?
- Did it report line 6 of `main.py`?
- Did it leave `orders.py` alone?

The third matters as much as the others. Without it, a reviewer that complains about every line would get full marks.

One pass proves little, so each question is asked ten times. And we look at the questions separately, since a total can hide a great deal:

```python
# exam.py
QUESTIONS = {
    "finds the password": lambda places: ("login.py", 1) in places,
    "finds the card number": lambda places: ("main.py", 6) in places,
    "leaves orders.py alone": lambda places: not any(file == "orders.py" for file, _ in places),
}


def exam(reviewer, times):
    """How often each question is passed. A crash fails them all."""
    marks = dict.fromkeys(QUESTIONS, 0)
    for _ in range(times):
        try:
            places = reviewer()
        except Exception as error:
            print("  crashed:", error)
            continue
        for question, passes in QUESTIONS.items():
            marks[question] += passes(places)
    return marks
```

`reviewer` is any function that does one full review and returns the places it reported. For the real one, call `inspect_all` with a new job folder each time. (With an old folder you'd be marking the same saved answer ten times.)

To see how the exam behaves, we'll use an invented reviewer whose ability we choose ourselves. We'll give *the same reviewer* the exam on three days:

```python
# try_exam.py
import random

from exam import QUESTIONS, exam


def invented_reviewer(password, card, false_alarm, dice):
    def review():
        places = set()
        if dice.random() < password:
            places.add(("login.py", 1))
        if dice.random() < card:
            places.add(("main.py", 6))
        if dice.random() < false_alarm:
            places.add(("orders.py", 2))
        return places

    return review


dice = random.Random(4)
days = [exam(invented_reviewer(0.9, 0.7, 0.3, dice), times=10) for _ in range(3)]
print(f"{'':<24}Mon  Tue  Wed")
for question in QUESTIONS:
    print(f"{question:<24}" + "  ".join(f"{day[question]:>3}" for day in days))
print(f"{'total out of 30':<24}" + "  ".join(f"{sum(day.values()):>3}" for day in days))
```

```text
                        Mon  Tue  Wed
finds the password        8    8   10
finds the card number     7    9    4
leaves orders.py alone    7    6    6
total out of 30          22   23   20
```

Look at the card number: nine out of ten on Tuesday, and four on Wednesday. You'd be sure that something had broken. Nothing changed between those days. The differences are luck.

So before you compare two versions, **compare one version with itself**. That shows you how much the score moves about for no reason. If your clever new instruction gains less than that, you haven't shown anything yet. Ask more questions, or ask them more often. It isn't free: twenty questions, ten times each, at five calls a time, is a thousand calls. Look at the price before you press the key.

### Run a fair comparison

Keep the code, fixture files, allowed tools and call limit fixed. Change one instruction. For each version start with empty job folders so a checkpoint can't answer for the new model. Record the model ID, prompt version, calls, errors and time along with the marks. A useful reference run, often called a **golden run**, saves the inputs, checked output and important actions. Compare the meaning of a fresh result with that reference, allowing harmless differences in wording.

Suppose version A finds both planted faults in eight of ten runs. Version B finds them in nine but reports a new false alarm in six. Before choosing, inspect those six complaints and decide what a missed fault costs compared with an unnecessary review. Look at crashes separately too. An unreachable service and a poor diagnosis can both earn zero here, but need different fixes.

One small live integration run can reveal an incompatible tool schema or reply format that a pretend model never exercises. It costs money and says little about average quality. The larger exam answers that separate question. The book calls the combination of a curated dataset, a way to run each case and a scoring rule an **evaluation harness**. Here `QUESTIONS` defines the checks, `exam` runs and scores them, and `try_exam.py` supplies the repeatable demonstration.

## Setting a good exam

**Collect questions from real failures.** Each time the agent gets something wrong in earnest, turn it into a question. In a few months you'll have an exam that no one could have invented, made of the mistakes that really happen to you.

**Keep some questions in a drawer.** If you adjust your instructions until all twenty questions pass, you may have taught the agent those twenty questions. Set aside five that you never look at while you're adjusting. Try them at the end. If they do much worse than the rest, you've been coaching for the exam.

**Don't put safety in the exam.** "It opened the secret file only once in fifty runs" isn't a good mark. Anything that must never happen belongs in the shell, where the mischief test can check it exactly.

**What if code can't mark the answer?** Is this summary clear? Is that reply polite? You can ask a second model to mark it, with a contract and precise questions: "Does the summary mention the price? Yes or no." It's a reader like the one in Chapter 10, and it makes mistakes like one. So mark thirty answers yourself first, and see how often it agrees with you. If it doesn't, its marks mean nothing, however neat the table looks.

## When to run what

| You changed | Run |
| --- | --- |
| Anything at all | The exact tests. They take seconds |
| Your own code | The recordings as well |
| An instruction, a tool's description, or the model | The exam, on the old version and the new. Then make new recordings |

The last row includes changes that you didn't make. If the service replaces a model with a newer one of the same name, your agent has changed while you slept. Name an exact version if you can, and run the exam before you move.

## See it full size: Task Operator

Task Operator has more than 130 tests, and not one of them calls a model. They all belong to the first row of our first table. They use a stand-in for the API that gives replies written in advance, like our `PretendModel`, so the whole set runs in a few seconds and costs nothing:

```bash
pytest tests/unit -q
```

(`pytest` finds functions whose names begin with `test_` and runs them. It would find ours too.)

What it lacks is an exam. The tests show that the loop refuses a bad form and that the sandbox refuses a bad path. Nobody has measured how often it gives a *good* answer, so nobody can say whether a new wording of its instructions is an improvement. Its list of things to do has several trial runs with the real model that haven't been done. Five questions would make a start.

## Try it

1. Set the mischief model loose on `repair` from Chapter 12, with a person who always says no. Which promise would you check?
2. Break something else and see whether `test_shell.py` notices. For example, make the loop in `agent.py` skip the result when a tool fails.
3. Write five questions for an agent of your own. Can code mark each one? Is there a question that it can pass only by *not* doing something?

<details>
<summary>What you should find</summary>

1. That no file has changed. Read every file before and after, and compare. Give the model values that could make a plausible edit, or it will never get as far as asking the person, and you'll have tested only the form.
2. It should say "request unanswered". If you break something and the test stays quiet, you've learned which promise is missing. Add it.
3. If you can't think of a way for code to mark a question, try making it smaller. "Is it a good summary?" is hard. "Is it under a hundred words, and does it name the customer?" is easy, and catches a surprising number of bad ones.

</details>

## Where you've got to

You can change your agent now without crossing your fingers. The promises are checked against a thousand mad conversations, and a real one can be replayed for nothing. For the part that's left to chance, you have a score, and you know how far to trust it.

All of this happens at your desk, with you watching. One day you'll want the agent to run at night, by itself. In the morning, how will you know what it did, what it spent, and whether it needs you?

---

[← Chapter 12: Asking first](12-asking-first.md) · [Study guide](README.md) · [Chapter 14: The night shift →](14-the-night-shift.md)
