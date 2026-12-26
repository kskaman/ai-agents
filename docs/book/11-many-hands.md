# Chapter 11: Many hands

*Book chapters 13, 14 · PDF pages 197–212, 213–228*

Run independent work together and resolve disagreements.

**Practice**  `python try_race.py` → `python try_fast.py` → `python try_failure.py` → `python try_overwrite.py` → `python try_queue.py` · [Get the files](README.md#practice-files)

You have twenty letters to post to an office that answers each one in ten seconds. Would you post the first, wait for its answer, then post the second?

That's what our reviewer does. It sends one file to the model and stands by the slot until the reply comes. Our computer is doing almost nothing in that time. It's waiting.

If the work consists of waiting, several workers can wait at once.

## What can be done at the same time

In Chapter 6 we drew the steps of a job as a graph, and saw that two steps can run together if neither needs the other's result. Look at the reviewer that way. No file's inspection needs another's, so they can all go at once. Putting the problems in order needs *all* of them, so it must wait.

That waiting step limits what we can gain. Say there are 23 files, and each inspection takes 10 seconds, as does the ordering at the end:

```python
from math import ceil

for workers in [1, 4, 8, 23, 100]:
    seconds = ceil(23 / workers) * 10 + 10
    print(f"{workers:>3} workers: {seconds} seconds")
```

```text
  1 workers: 240 seconds
  4 workers: 70 seconds
  8 workers: 40 seconds
 23 workers: 20 seconds
100 workers: 20 seconds
```

Four workers save nearly three minutes. A hundred do no better than twenty-three, because there are only 23 files, and the last step still takes its ten seconds.

Notice what doesn't change. In this example the model processes the same requests, so the token bill stays the same. The saving is in waiting time. In a live run, rate limits or retries may change both the time and the cost.

**Orchestration** means deciding who works next, what information they receive, how to combine results and when to stop. **Concurrency** means several tasks can make progress during the same period. **Parallel execution** means some work actually happens at the same time. A single Python program can overlap network waits using threads or asynchronous calls. In both cases you need a limit on work in flight and a way to relate each result to its input.

In a branch-and-merge design each worker receives the same read-only snapshot, produces a separate result and sends it to a coordinator. The merge is the point where we decide whether results agree. If one branch needs another's output, draw a dependency instead of starting both.

## A foreman made of code

Somebody has to hand out the files and gather the results. Should that be a model?

Ask the question from Chapter 2. Is there an exact rule? "Give the next file to whoever is free" is as exact as they come. So the foreman is our own code. The workers never talk to each other. Each gets one piece of work, does it in a fresh conversation, and hands back a checked form.

![The foreman, which is your code, hands files to workers. Each works in its own conversation. The foreman gathers the results in the original order. If any failed, it stops and says so, and the finished work stays saved.](images/ch11-many-hands.svg)

Python can run several functions at once in **threads**. A thread is one worker following the program, and all of them share the same memory. That sharing is convenient, and it's also where the trouble comes from.

## Two workers and one counter

Our `Meter` stops the spending at a limit. Read its two important lines again as if two workers were reading them together:

```text
if self.calls >= self.limit: stop
self.calls += 1
```

Nine calls out of ten have been used. Worker A looks: nine, so there's room for one. Before A writes down "ten", worker B looks: nine, so there's room for one. Both go ahead, and we've made eleven calls.

Usually the gap between looking and writing is far less than a thousandth of a second, so this might happen once in a month of running. That makes it worse, because you'll never catch it in a test. Let's widen the gap on purpose:

```python
# try_race.py
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

LIMIT = 3


class Counter:
    calls = 0


def careless(counter, lock):
    if counter.calls < LIMIT:
        time.sleep(0.05)  # the gap, made wide enough to see
        counter.calls += 1


def careful(counter, lock):
    with lock:
        careless(counter, lock)


for worker in [careless, careful]:
    counter, lock = Counter(), Lock()
    with ThreadPoolExecutor(max_workers=8) as pool:
        for _ in range(8):
            pool.submit(worker, counter, lock)
    print(f"{worker.__name__}: limit {LIMIT}, calls made {counter.calls}")
```

```text
careless: limit 3, calls made 8
careful: limit 3, calls made 3
```

In this run all eight careless workers looked before any of them wrote. Your number may differ. This is called a **race condition**: the result depends on who gets there first.

The cure is a **lock**. Think of a room with one key. Whoever holds the key may look and write, and everyone else waits at the door. It works only if looking and writing happen inside the same visit.

## Make the shared things safe

What do our workers share? Go through the list:

| Shared thing | Safe? |
| --- | --- |
| The text of the files | Yes. Everyone reads it and nobody changes it |
| The saved results | Yes. Each step has a file of its own |
| The spending meter | No. Everyone adds to it |
| The diary | No. Everyone writes in one file |
| The box of cards | Yes, because only the foreman opens it |

That's less trouble than you might expect, thanks to earlier choices. We saved one file for each step because it made resuming simple. Now it also means that no two workers write to the same place.

Two things need a lock:

```python
# many_hands.py
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

from jobs import JobFolder
from meter import Meter, OutOfBudget
from reviewer import collect, inspect, numbered, rank, write_report


class SharedMeter(Meter):
    def __init__(self, model, limit):
        super().__init__(model, limit)
        self.lock = Lock()

    def __call__(self, messages, menu):
        with self.lock:
            if self.calls >= self.limit:
                raise OutOfBudget(f"used all {self.limit} calls. Run it again to carry on.")
            self.calls += 1
        return self.model(messages, menu)  # outside the lock


class SharedJobFolder(JobFolder):
    def __init__(self, folder):
        super().__init__(folder)
        self.lock = Lock()

    def note(self, event, step, **details):
        with self.lock:
            super().note(event, step, **details)


class SomeFailed(Exception):
    pass


def share_out(work, items, workers):
    """Do work(item) for every item, several at a time. Results come back in order."""
    with ThreadPoolExecutor(max_workers=workers) as pool:
        promises = [pool.submit(work, item) for item in items]
    # Leaving the `with` block waits until everyone has finished.
    errors = [promise.exception() for promise in promises if promise.exception()]
    if errors:
        raise SomeFailed(f"{len(errors)} of {len(items)} failed. The first reason: {errors[0]}")
    return [promise.result() for promise in promises]


def fast_review(folder, model, job, memory, today, workers=4):
    files, left_out = collect(folder)
    keys = [file.name.replace("/", "__").casefold() for file in files]
    if len(keys) != len(set(keys)):
        raise ValueError("Two files share a checkpoint name")
    notes = share_out(lambda file: inspect(file, files, model, job), files, workers)
    found = numbered([problem for each in notes for problem in each])
    found, reason = rank(found, model, job, memory, today)
    return write_report(files, left_out, found, reason)
```

One subtle collision comes from our own naming rule. Both `shop/cart.py` and `shop__cart.py` would save to the same page. The extra check rejects such jobs before launching threads. These locks cover one shared Python object. Two independent processes pointed at the same folder would still race. Give each run its own folder or use storage with coordinated writes.

In `SharedMeter`, the call to the model is outside the lock. If you put it inside, each worker would hold the key while waiting for a reply, and we'd be back to one at a time, with more code.

## Does it work?

We'll make a small market with eight stalls, and a pretend model that takes half a second over each file. It really does look for something this time, though all it can spot is the word `PASSWORD`:

```python
# market.py
import json
import time
from datetime import date
from pathlib import Path

from memory import Memory
from pretend import asks

MARKET = Path("market")
MARKET.mkdir(exist_ok=True)
for n in range(1, 9):
    text = f'PASSWORD = "stall{n}"\n' if n in (3, 7) else f"PRICE = {n}\n"
    (MARKET / f"stall_{n}.py").write_text(text, encoding="utf-8")

CARDS = Memory("market_cards.json")
TODAY = date(2027, 1, 10)


def slow_reader(messages, menu):
    data = json.loads(messages[0]["content"].split("Your input:\n")[1])
    if "problems" in data:  # it's being asked to put them in order
        numbers = [problem["number"] for problem in data["problems"]]
        return [asks("r", "submit_result", numbers=numbers, reason="Both are equally bad.")]
    time.sleep(0.5)
    problems = [{"quote": line, "problem": "Password in the code", "priority": "high"}
                for line in data["text"].splitlines() if line.startswith("PASSWORD")]
    return [asks("i", "submit_result", problems=problems)]
```

```python
# try_fast.py
import io
import time
from contextlib import redirect_stdout
from tempfile import mkdtemp

from many_hands import SharedJobFolder, SharedMeter, fast_review
from market import CARDS, MARKET, TODAY, slow_reader

reports = []
for workers in [1, 2, 4]:
    model = SharedMeter(slow_reader, limit=20)
    start = time.perf_counter()
    with redirect_stdout(io.StringIO()):  # hide the trace for now
        reports.append(fast_review(MARKET, model, SharedJobFolder(mkdtemp()), CARDS, TODAY, workers))
    print(f"{workers} workers: {time.perf_counter() - start:.0f} seconds, {model.calls} calls")

print("Same report every time:", reports[0] == reports[1] == reports[2])
print(reports[0])
```

```text
1 workers: 4 seconds, 9 calls
2 workers: 2 seconds, 9 calls
4 workers: 1 seconds, 9 calls
Same report every time: True
Files read: 8. Problems found: 2.
First because: Both are equally bad.

1. stall_3.py, line 1 (high)
   Password in the code
   > PASSWORD = "stall3"

2. stall_7.py, line 1 (high)
   Password in the code
   > PASSWORD = "stall7"
```

Four seconds became one, for the same nine calls.

The line I like best is "Same report every time". Workers finish in an unpredictable order. If we'd numbered the problems as they came in, stall 7 might be first today and second tomorrow, and the saved ranking would no longer match. `share_out` puts the results back in the order of the files. **Let the workers finish in any order, and never let the answer show it.**

(`mkdtemp` makes a new empty folder on each run. With a fixed one, the second run would find everything done and take no time.)

## When a worker fails

One worker's connection drops while the others are doing well. We could throw everything away, or pretend it didn't happen and write a report with a file missing.

`share_out` does neither. It lets everyone finish, and then stops and says how many failed. The good work is already saved, so running it again does only what's left. Let's cause a failure by allowing too few calls:

```python
# try_failure.py
import io
from contextlib import redirect_stdout
from tempfile import mkdtemp

from many_hands import SharedJobFolder, SharedMeter, SomeFailed, fast_review
from market import CARDS, MARKET, TODAY, slow_reader

job = SharedJobFolder(mkdtemp())
for limit in [5, 20]:
    model = SharedMeter(slow_reader, limit)
    try:
        with redirect_stdout(io.StringIO()):
            report = fast_review(MARKET, model, job, CARDS, TODAY)
        print(report.splitlines()[0])
    except SomeFailed as error:
        print("STOPPED:", error)
    print("Calls used:", model.calls)
```

```text
STOPPED: 3 of 8 failed. The first reason: used all 5 calls. Run it again to carry on.
Calls used: 5
Files read: 8. Problems found: 2.
Calls used: 4
```

The first run read five files. The second read the other three and put the problems in order, which is four calls. Which five were read first may differ from one run to the next, and it doesn't matter.

## How many workers?

More is not always better. The service that runs the model limits how much you may send in a minute. Go over, and it turns you away for a while. The `anthropic` package tries a refused call again a couple of times by itself, but forty impatient workers will use that up. Start with four. If nothing is refused and you're still waiting, try eight.

A crowd also makes mistakes quickly. If your instructions are wrong, one worker spends a little before you notice, and twenty spend it all. Run a new job with one worker and a low limit first.

## When two want the same file

Our workers only read. Suppose we let them make repairs. Two of them open `prices.py`. One adds a tax rate, the other corrects a price, and each saves its own version:

```python
# try_overwrite.py
from pathlib import Path

path = Path("prices.py")
path.write_text("BREAD = 2\n", encoding="utf-8")

seen_by_a = path.read_text(encoding="utf-8")
seen_by_b = path.read_text(encoding="utf-8")
path.write_text(seen_by_a + "TAX = 0.2\n", encoding="utf-8")
path.write_text(seen_by_b.replace("2", "3"), encoding="utf-8")
print("Careless:", path.read_text(encoding="utf-8").split("\n"))


def save_if_unchanged(path, seen, new):
    if path.read_text(encoding="utf-8") != seen:
        return "Error: the file has changed since you read it. Read it again, then redo your change."
    path.write_text(new, encoding="utf-8")
    return "Saved."


path.write_text("BREAD = 2\n", encoding="utf-8")
print("A:", save_if_unchanged(path, seen_by_a, seen_by_a + "TAX = 0.2\n"))
print("B:", save_if_unchanged(path, seen_by_b, seen_by_b.replace("2", "3")))
```

```text
Careless: ['BREAD = 3', '']
A: Saved.
B: Error: the file has changed since you read it. Read it again, then redo your change.
```

In the careless version the tax rate is gone. Nobody made a mistake that you could see by reading either worker's reply.

`save_if_unchanged` notices, and tells the worker what to do next. It also looks and then writes, so with real threads it needs a lock around it, for the reason we've just seen.

There's a simpler cure. **Give each file one owner.** Don't hand two workers jobs that touch the same file. Or let workers only *propose* changes, on a form, and have the foreman make them one at a time. Preventing the clash takes less thought than repairing it.

## Other shapes

Handing out equal pieces is the commonest arrangement, and it isn't the only one:

| Shape | How it works | Use it when |
| --- | --- | --- |
| A line | Each step feeds the next (Chapter 6) | The stages are always the same |
| Sharing out | A foreman hands out equal pieces | There are many similar items |
| A model as foreman | One agent chooses which specialist to ask, and when | You can't tell in advance who'll be needed |
| A shared board | Agents read and write notes in one place | The solution grows a bit at a time, and nobody knows the order |

The third sounds like a big step, and you've already built it. A specialist can be a *tool*. Its function calls `run_agent` with its own instructions and toolbox, and returns the answer. To the foreman it looks like any other item on the menu. Give it a meter, because an agent that can start other agents can spend money surprisingly fast.

Shared boards are the hardest to get right. Everything on them is shared, so everything in this chapter applies at once. Start at the top of the table.

### Choose the coordination pattern

Imagine reviewing the bakery again. The choice depends on when you can name the work and who needs whose result.

* **Sequential handoff** works for inspection followed by ranking. Ranking needs the complete list.
* **Supervisor and workers** fit a known list of eight stalls. A fixed routing table could send Python files to a code reader and Markdown files to a documentation reader. Define what happens to unknown types.
* **Blackboard** means workers publish facts to a shared store. Give each worker a separate place to write, record which input version it saw, and take a snapshot before others read. Otherwise today's answer can depend on who finished a millisecond earlier.
* **Task queue** fits a job where a file reveals another file to inspect. Workers take pending tasks and may add more. Set a limit and remember what has already been scheduled.

Try this queue without threads so you can see the order clearly.

```python
# try_queue.py
from collections import deque

imports = {"main": ["orders", "prices"], "orders": ["prices"], "prices": ["main"]}
pending = deque(["main"])
seen = {"main"}
while pending:
    name = pending.popleft()
    print("Read", name)
    for other in imports.get(name, []):
        if other not in seen:
            if len(seen) >= 10:
                raise RuntimeError("Too many files")
            seen.add(other)
            pending.append(other)
```

Expect `main`, `orders`, `prices` exactly once. Draw the arrow from prices back to main. Without `seen`, the queue would never drain. With threads, protect the check and addition together. With a restartable queue, distinguish scheduled, in progress and finished so a crashed worker's item can be recovered.

### Merge meaning as well as files

Worker A recommends storing prices in pence. Worker B changes the invoice to treat every number as pounds. They edited different files. A file collision check sees no problem. Pass 250 through the joined system and assert that the invoice reads £2.50. That is a **semantic conflict**, a disagreement about meaning. Combine independent results, apply an agreed rule when one source has authority, and preserve both proposals for review when the rule can't decide. A timeout also needs an explicit decision. Our pool waits for everyone, so give slow network calls their own timeout.

## See it full size: Task Operator

Task Operator runs one agent, but it already meets this question in a small way. A model may ask for several tools in a single reply, and `react_loop` runs them one after another:

```python
# From task_operator/agent/react_loop.py
for block in response.content:
    if block.type != "tool_use":
        continue
```

Could they run together? All seven tools only look things up, or work something out, so no two could clash over a file. It would be worth doing if they were slow, and they're not: reading a file takes a moment, and the wait is for the model. On the day it gets a tool that writes files, running them one at a time will turn out to have been a good default.

## Try it

1. Put the model call inside the lock in `SharedMeter` and run `try_fast.py`. What happens to the times?
2. Use `share_out` for the checks in Chapter 10. Which parts can go side by side, and what must wait?
3. Read `diary.jsonl` after a run with four workers. (Use a fixed folder so that you can find it.) How is it different from the one in Chapter 7?

<details>
<summary>What you should find</summary>

1. All three take about four seconds. The workers are queuing for the key.
2. Every check can go side by side, since each concerns one complaint. They must wait until the finding is finished, unless you start checking each file's complaints as soon as that file is done. Decide what to keep and what to reject after all the verdicts are in, in the original order, so that the numbers come out the same every time.
3. The entries are mixed: several steps start before the first one finishes. Each line carries the name of its step, so you can still follow any one of them. Without the names it would be useless.

</details>

## Where you've got to

Your agents can now work side by side. The shared meter enforces a call count and the coordinator preserves input order. Identical reports also require identical worker results, which a live model may not give. The foreman is about twenty lines of ordinary code.

Everything so far has ended in a report, and a person decides what to do about it. The next step is to let an agent change something: edit a file, send a message, place an order. Then a mistake is no longer a wrong sentence on a page. When should the program stop and ask you first?

---

[← Chapter 10: A second reader](10-a-second-reader.md) · [Study guide](README.md) · [Chapter 12: Asking first →](12-asking-first.md)
