# Chapter 6: Jobs too big for one conversation

*Book chapter 8 · PDF pages 117–132*

Find the information lost between steps.

**Practice**  `python review.py` → `python try_wiring.py` → `python try_handoff.py` → `python try_order.py` → `python try_plan.py` · [Get the files](README.md#practice-files)

Ask your agent to read one note and it does well. Ask it to read forty files, compare them and recommend what to fix first, and something odd happens. It starts well. By the tenth file its remarks are getting vague. The final advice could apply to any project on Earth.

The tools work and the answer fits its contract. So what went wrong?

## A desk covered in paper

Think of doing that job yourself at a small desk, with a rule that no paper may ever be put away. By the time you sit down to write the recommendations, you're looking for four useful remarks under forty printouts.

We worked out in Chapter 3 what this costs. If each file adds 1,000 tokens, ten rounds send 55,000 tokens in total. Forty rounds send 40 × 41 / 2 = 820 thousand. Most of that is old material, sent again each time and no longer needed.

There are two more problems. The model may begin recommending before it has finished reading, because nothing marks where one stage ends and another begins. And if the reading goes badly, you only find out when you see the final answer.

What would you do at the desk? You'd read the files and write a page of notes. Then you'd clear the desk, keep the page, and write your recommendations from it.

## Steps, with a contract between them

We can do the same. Split the job into steps. Each step is a fresh conversation, with its own instructions and only the tools it needs. All it hands to the next step is a small, checked form.

![Three steps in a row: discover, analyse and recommend. Each result is checked before the next step sees it. A rejected result goes back to the step that made it.](images/ch06-pipeline.svg)

In terms of the locked room, there are now three rooms in a row. The second person never sees the first one's pile of paper. They get one page, and we read it before passing it on.

This arrangement is called a **pipeline**, and we have already built the hard part. A step is one call to `run_agent`.

```python
# pipeline.py
from dataclasses import dataclass

from agent import run_agent
from pydantic import BaseModel
from tools import Toolbox


@dataclass
class Step:
    name: str
    instructions: str
    takes: type[BaseModel]
    gives: type[BaseModel]
    toolbox: Toolbox
    model: object

    def run(self, data):
        if not isinstance(data, self.takes):
            raise TypeError(f"{self.name} needs {self.takes.__name__}")
        print(f"[{self.name}] receives {len(data.model_dump_json())} characters")
        question = f"{self.instructions}\n\nYour input:\n{data.model_dump_json()}"
        return run_agent(question, self.model, self.toolbox, self.gives)


class Pipeline:
    def __init__(self, *steps):
        for earlier, later in zip(steps, steps[1:]):
            if earlier.gives is not later.takes:
                raise TypeError(
                    f"{earlier.name} gives {earlier.gives.__name__}, "
                    f"but {later.name} takes {later.takes.__name__}."
                )
        self.steps = steps

    def run(self, data):
        for step in self.steps:
            data = step.run(data)
        return data
```

`Pipeline.run` is three lines long. Each step's answer becomes the next step's input. Because `run_agent` returns only answers that fit the contract, a result with the wrong shape stops at that step. The extra check at the start of `Step.run` also covers the input you supply yourself. A well-shaped mistake can still pass.

## Build one

We'll review a tiny project with two files in it. First, the forms that pass between the steps:

```python
# review_contracts.py
from typing import Literal

from pydantic import BaseModel, Field


class Request(BaseModel):
    goal: str


class FileList(BaseModel):
    files: list[str] = Field(min_length=1)


class Finding(BaseModel):
    file: str
    problem: str = Field(max_length=200)
    priority: Literal["low", "medium", "high"]


class Findings(BaseModel):
    findings: list[Finding]


class Advice(BaseModel):
    fix_first: str
    reason: str = Field(max_length=300)
```

`Literal["low", "medium", "high"]` allows those three words and no others. If the model writes "moderate", we hear about it now, and not in some later step that was looking for "medium".

Now the pipeline itself, with three scripted models:

```python
# review.py
from pathlib import Path

from pipeline import Pipeline, Step
from pretend import PretendModel, asks
from pydantic import BaseModel
from review_contracts import Advice, FileList, Findings, Request
from tools import Tool, Toolbox, safe_path

PROJECT = Path("shop")
PROJECT.mkdir(exist_ok=True)
(PROJECT / "cart.py").write_text("def total(prices):\n    return sum(prices)\n", encoding="utf-8")
(PROJECT / "login.py").write_text("PASSWORD = 'letmein'\n", encoding="utf-8")


class NoInputs(BaseModel):
    pass


class FileName(BaseModel):
    name: str


toolbox = Toolbox(
    [
        Tool("list_files", "List the project's files.", NoInputs,
             lambda: ", ".join(sorted(path.name for path in PROJECT.iterdir()))),
        Tool("read_file", "Read one project file.", FileName,
             lambda name: safe_path(PROJECT, name).read_text(encoding="utf-8").strip()),
    ]
)

discover = Step(
    "discover", "List the project's files. Don't judge them yet.",
    takes=Request, gives=FileList, toolbox=toolbox.only("list_files"),
    model=PretendModel(
        [asks("a1", "list_files")],
        [asks("a2", "submit_result", files=["cart.py", "login.py"])],
    ),
)

analyse = Step(
    "analyse", "Read each file and note any problem. Don't give advice yet.",
    takes=FileList, gives=Findings, toolbox=toolbox.only("read_file"),
    model=PretendModel(
        [asks("b1", "read_file", name="cart.py"), asks("b2", "read_file", name="login.py")],
        [asks("b3", "submit_result", findings=[
            {"file": "login.py", "problem": "Password in the code", "priority": "urgent"}])],
        [asks("b4", "submit_result", findings=[
            {"file": "login.py", "problem": "Password in the code", "priority": "high"}])],
    ),
)

recommend = Step(
    "recommend", "Choose what to fix first. You can't see the files, only these findings.",
    takes=Findings, gives=Advice, toolbox=toolbox.only(),
    model=PretendModel(
        [asks("c1", "submit_result", fix_first="login.py",
              reason="Anyone who can read the code can log in.")],
    ),
)

if __name__ == "__main__":
    advice = Pipeline(discover, analyse, recommend).run(Request(goal="Make the shop safer"))
    print("FIX FIRST:", advice.fix_first, "-", advice.reason)
```

```text
[discover] receives 30 characters
  round 1: list_files {}
           cart.py, login.py
  round 2: submit_result {'files': ['cart.py', 'login.py']}
           Accepted.
[analyse] receives 32 characters
  round 1: read_file {'name': 'cart.py'}
           def total(prices):
    return sum(prices)
  round 1: read_file {'name': 'login.py'}
           PASSWORD = 'letmein'
  round 2: submit_result {'findings': [{'file': 'login.py', 'problem': 'Password in the code', 'priority': 'urgent'}]}
           Error: findings.0.priority: Input should be 'low', 'medium' or 'high'. Fix this and submit again.
  round 3: submit_result {'findings': [{'file': 'login.py', 'problem': 'Password in the code', 'priority': 'high'}]}
           Accepted.
[recommend] receives 85 characters
  round 1: submit_result {'fix_first': 'login.py', 'reason': 'Anyone who can read the code can log in.'}
           Accepted.
FIX FIRST: login.py - Anyone who can read the code can log in.
```

Follow what each step received. `recommend` got 85 characters. It never saw the source code, and it has no tools to go and look, so it has to work from the findings.

Also look at what happened to "urgent". The mistake was caught inside `analyse` and corrected there. `recommend` never knew about it.

## Catch wiring mistakes before you pay

What if we connect the steps in the wrong order?

```python
# try_wiring.py
from pipeline import Pipeline
from review import analyse, discover, recommend

try:
    Pipeline(discover, recommend, analyse)
except TypeError as error:
    print(error)
```

```text
discover gives FileList, but recommend takes Findings.
```

The error appeared while we were building the pipeline, before a single call to a model.

### Follow the information that disappeared

Run `python review.py` once. Draw three arrows on paper and label each with what the next person can actually know.

| After | What survives | What disappears |
| --- | --- | --- |
| Discovery | Two file names | The user's goal |
| Analysis | A priority and a problem in login.py | The list of files checked and their contents |
| Recommendation | A file to fix and a reason | The original observation |

Try changing the goal to “Make checkout faster.” The scripted result stays the same. Even a live analyst couldn't see the new goal through this wiring. If priorities depend on it, carry the original goal alongside the file list and findings. Have the shell copy it so the model can't accidentally rewrite it.

Here's a second check to try in a new process. Reusing a scripted step after it has consumed its replies can give an unrelated `IndexError`.

```python
# try_handoff.py
from review import discover, analyse, recommend
from review_contracts import Request

listed = discover.run(Request(goal="Make the shop safer"))
report = analyse.run(listed)
advice = recommend.run(report)
reported = {item.file for item in report.findings}
if not reported <= set(listed.files):
    raise ValueError("Finding outside the file list")
if advice.fix_first not in reported:
    raise ValueError("Recommendation has no matching finding")
print("Supported choice:", advice.fix_first)
```

Expect `Supported choice: login.py`. Change only the recommendation in `review.py` to `cart.py`. It is a real file, so a check against the directory would pass. Our second check rejects it because no finding supports that choice. Restore the original. For an empty report, design an explicit “nothing to fix” outcome before asking for a file name.

## Where to cut

Deciding where one step ends and the next begins takes judgement. Look for a place where:

- a lot of material can be boiled down to a little, as when forty files become a page of findings;
- the tools change, because reading files and writing advice need different ones;
- you'd like to check the work before going on.

If you can't find any of these, you may not need a cut. Every step adds at least one more call to the model. A twelve-step pipeline for a two-minute job is slow and costly, and gives mistakes more places to creep in. Start with one agent. Split it when you see it struggle, and only as far as that cures the trouble.

## When steps don't form a line

Suppose you're comparing three web frameworks. You plan, then study each one, then compare them. The three studies don't depend on each other, so there's no reason for the third to wait for the first two.

Write down what each step needs, and Python will work out the order for you:

```python
# try_order.py
from graphlib import TopologicalSorter

needs = {
    "study Django": {"plan"},
    "study FastAPI": {"plan"},
    "study Flask": {"plan"},
    "compare": {"study Django", "study FastAPI", "study Flask"},
}

order = TopologicalSorter(needs)
order.prepare()
while order.is_active():
    ready = sorted(order.get_ready())
    print("Can run now:", ", ".join(ready))
    order.done(*ready)
```

```text
Can run now: plan
Can run now: study Django, study FastAPI, study Flask
Can run now: compare
```

Steps on the same line can run at the same time. The arrangement has a long name, **directed acyclic graph** or DAG. *Directed* means the arrows have a direction. *Acyclic* means that if you follow them, you never come back to where you began. If you did, two steps would each be waiting for the other, and `prepare()` would raise an error.

## When you don't know the steps

We chose those three steps ourselves. "Fix this failing test" and "write a blog post" need different ones, and we can't prepare a pipeline for every request.

So let the model propose the steps, and make the proposal a contract:

```python
# try_plan.py
from contracts import explain
from pydantic import BaseModel, Field, ValidationError, model_validator


class PlanStep(BaseModel):
    number: int = Field(ge=1)
    task: str
    needs: list[int] = Field(default_factory=list)


class Plan(BaseModel):
    goal: str
    steps: list[PlanStep] = Field(min_length=1, max_length=8)

    @model_validator(mode="after")
    def needs_come_first(self):
        done = set()
        for step in self.steps:
            if step.number in done:
                raise ValueError(f"duplicate step {step.number}")
            missing = set(step.needs) - done
            if missing:
                raise ValueError(f"step {step.number} needs {sorted(missing)}, not done by then")
            done.add(step.number)
        return self


try:
    Plan.model_validate({
        "goal": "Fix the failing test",
        "steps": [
            {"number": 1, "task": "Change the code", "needs": [2]},
            {"number": 2, "task": "Find the cause"},
        ],
    })
except ValidationError as error:
    print(explain(error))
```

```text
input: Value error, step 1 needs [2], not done by then
```

This plan wanted to change the code before finding the cause, and the contract refused it. A plan that passes can be shown to a person, who may say, "Skip step 3." At that point no step has run, and changing your mind is cheap.

Remove the dependency from step 1. The same unwise order now passes. The validator checks declared dependencies and unique IDs. It can't discover a missing business rule. If a test must fail before an edit is allowed, enforce that in the executor. Similarly, `order.done` above simulates success. In a real graph mark a step done only when its output is available and valid.

One call decides what to do, and the shell then carries it out step by step. This is called a **planner and executor**.

## Which one should I use?

| Your situation | Use |
| --- | --- |
| A short task, or a question that may need anything | One agent loop |
| The same stages every time | A pipeline |
| Some stages can run side by side | A graph of steps |
| Every request needs different stages | A planner and executor |

They combine well. Our pipeline already has an agent loop inside each step.

## See it full size: Task Operator

Task Operator doesn't have a pipeline yet. This chapter is its next piece of work, and most of the parts are waiting. Its `react_loop` accepts a contract, a choice of tools and a fresh history, which is what a step needs:

```python
# From a possible next version of Task Operator (not written yet)
found = react_loop(
    "List the project's Python files. Don't judge them yet.",
    output_model=FileList,
    tags=["filesystem"],
)
```

What's missing is the `Pipeline` that checks the joints between steps, and a way to give each step its own system prompt.

## Try it

1. Add a fourth step, `check`, which takes `Advice` and returns `approved: bool` and `problems: list[str]`. Refuse the combination of approved *and* problems.
2. Replace the three pretend models with `claude` from Chapter 5. Are the findings sensible? (This costs a little money.)
3. Give `recommend` the `read_file` tool. Does the real model go back to the files?

<details>
<summary>What you should find</summary>

1. Use `model_validator`, as `Plan` does. A reviewer who approves work and lists faults in it has contradicted itself, and an exact rule can catch that.
2. Read the trace as well as the advice. Look at how often a contract sent something back.
3. Sometimes it will. An instruction asks the model not to, while a missing tool means it can't.

</details>

## Where you've got to

Take a look at your folder. You have a loop, a set of contracts, a toolbox with a fence, and a pipeline. There's no framework in it, and you know why each line is there.

It still forgets everything when the program stops. If a pipeline fails at step 3, you start again from step 1. In Chapter 7 we'll save the work along the way.

---

[← Chapter 5: Tools, and how to hand them over safely](05-tools.md) · [Study guide](README.md) · [Chapter 7: Picking up where you left off →](07-picking-up-where-you-left-off.md)
