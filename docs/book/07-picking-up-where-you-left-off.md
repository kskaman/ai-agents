# Chapter 7: Picking up where you left off

*Book chapter 9 · PDF pages 133–148*

Resume a failed job and spot stale results.

**Practice**  `python first_run.py` → `python second_run.py` → `python read_diary.py` → `python try_fingerprint.py` · [Get the files](README.md#practice-files)

Imagine the pipeline from Chapter 6 stops halfway through the last step. We'll simulate that with a Python exception.

What's left? The file list was finished and checked. So were the findings, and you paid for both. But they lived in Python variables, and those vanished with the program. When you start again, you start from nothing, and you pay again.

## What starting over costs

Let's return to the twenty-step task from Chapter 1. This time, suppose that each step has a 95% chance of finishing. The other 5% of the time something stops the program: the network drops, or the service is busy, or your laptop goes to sleep. How many steps will you run, on average, before the job is done?

If finished work is kept, it's easy. Each step takes 1/0.95 tries on average, so twenty steps take about 21.

If every stop sends you back to the beginning, build the answer up one step at a time. Say you already know the average cost of getting through some number of steps. To get through one more, you pay that cost and then try the new step once. That works 95% of the time, and otherwise you do the whole lot again. So on average you divide by 0.95:

```python
def cost_of_starting_over(steps, chance):
    cost = 0
    for _ in range(steps):
        cost = (cost + 1) / chance
    return cost


for chance in [0.95, 0.80]:
    print(f"{chance:.0%} per step: keep work {20 / chance:.0f}, start over {cost_of_starting_over(20, chance):.0f}")
```

```text
95% per step: keep work 21, start over 36
80% per step: keep work 25, start over 429
```

At 95%, starting over is a nuisance. At 80%, you'd run 429 steps to finish a job of twenty. The percentages are invented, but the lesson doesn't depend on them: the less reliable the steps, the more it matters to keep what you've finished.

## What should we save?

The information a program needs to carry on after a stop is called its **state**. Which information is that?

The first idea most people have is to save the whole conversation. We already have it in a list. But think of the desk from Chapter 6. After each step we threw away the pile of paper and kept one checked page. The next step never sees the pile, so it can't need the pile to carry on.

**Save the page.** For each finished step, that means the result that passed its contract.

A chat is different. There, the next reply depends on everything said so far, so the conversation *is* the state. Ask what the next piece of work will read, and save that.

Now, how do we record which steps are done? We could keep a list of finished steps in one file and the results in others. Then one day the program stops between writing the two. The list says step 2 is done, and there's no result for step 2. Which do we believe?

We can avoid the question. A step counts as done if its saved result matches this job and still passes validation. There's no second record to disagree with the first.

![Before each step your code looks for a saved result that matches. If there is one, it goes straight to the next step. If not, the step runs, and its result is saved before moving on. If the step fails, the program stops, and the next run starts from the same check.](images/ch07-resume.svg)

## Two traps

**The old answer to a different question.** On Monday you ask for a review to "make the shop safer". On Tuesday you ask how to "make the shop faster", using the same folder. The saved results are sitting there, and they're about safety. If all we check is whether a file exists, Tuesday's question gets Monday's answer.

So we store a **fingerprint** with each result: a short code worked out from the step's instructions and its input. Change one letter of either and the code comes out different. Before trusting a saved result, we work out the fingerprint again and compare.

**The half-written file.** Writing a file takes time. If the power goes in the middle, you're left with half a file. So we write to a temporary file first, and rename it when it's complete. The rename either happens or it doesn't. If the program is stopped during the write, the half-written part is in the temporary file, which nobody reads.

Here are both ideas in code:

```python
# jobs.py
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

from pydantic import ValidationError


def fingerprint(step, data):
    text = json.dumps([step.instructions, data.model_dump_json()])
    return hashlib.sha256(text.encode()).hexdigest()[:16]


class JobFolder:
    """The saved results of one job, and a diary of what happened."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    def save(self, name, mark, result):
        page = {"version": 1, "fingerprint": mark, "result": result.model_dump(mode="json")}
        temporary = self.folder / f"{name}.tmp"
        temporary.write_text(json.dumps(page, indent=2), encoding="utf-8")
        os.replace(temporary, self.folder / f"{name}.json")

    def load(self, name, mark, contract):
        """The saved result, or None if this step has to be done."""
        path = self.folder / f"{name}.json"
        if not path.exists():
            return None
        try:
            page = json.loads(path.read_text(encoding="utf-8"))
            if page["version"] != 1 or page["fingerprint"] != mark:
                return None
            return contract.model_validate(page["result"])
        except (ValueError, KeyError, TypeError, ValidationError):
            return None  # damaged, or from an older contract

    def note(self, event, step, **details):
        line = {"time": datetime.now().isoformat(timespec="seconds"), "event": event, "step": step}
        with open(self.folder / "diary.jsonl", "a", encoding="utf-8") as diary:
            diary.write(json.dumps(line | details) + "\n")
```

Look at the last lines of `load`. The file has been out of our hands since we wrote it. Someone may have edited it, or we may have changed the contract last week. So a saved result goes through the contract again on its way in, just as a reply from the model does. If it doesn't fit, we haven't lost much. We do the step again.

The version number describes the meaning of a saved page. Suppose version 1 stores prices in cents and version 2 in dollars. Both might accept the number 250. Without a version check, a perfectly valid old page can make a $2.50 item cost $250. For these inexpensive read-only steps we can recompute. If recomputing is costly, write a conversion, validate its result and keep the original until you've checked the conversion.

This example assumes trusted, unique step names and one writer per job folder. Replacing a file in the same directory keeps a reader from seeing a partly written new page on filesystems with atomic replacement. It doesn't coordinate competing writers or guarantee a disk survives a power failure.

### State, status and history

Keep one folder per logical job. Its name is a simple **run ID**. In a multi-user service use a unique identifier, record the original goal and keep the project identity beside it. A status display can read the pages without making model calls.

| What you want to know | Where to look |
| --- | --- |
| Can I skip analysis? | Verify the saved fingerprint and validate the result |
| Did a worker attempt the step? | Look for a started event in the diary |
| How many times did it fail? | Count failure events for this step and job |
| Is a worker still alive? | Check a current worker signal or a lock with a recovery rule |

A “started” line alone can't tell you whether a worker is active, slow or dead. Chapter 14 adds an independent freshness check. When comparing two runs keep separate folders, then compare inputs, step times, retries and final output. Replaying the same folder may simply measure how fast your disk is.

## A pipeline that remembers

Only `run` has to change, so we'll build on the `Pipeline` we have:

```python
# saved_pipeline.py
from jobs import fingerprint
from pipeline import Pipeline


class SavedPipeline(Pipeline):
    def __init__(self, job, *steps):
        super().__init__(*steps)
        self.job = job

    def run(self, data):
        for step in self.steps:
            mark = fingerprint(step, data)
            result = self.job.load(step.name, mark, step.gives)
            if result is None:
                result = self.do(step, data, mark)
            else:
                print(f"[{step.name}] already done")
                self.job.note("reused", step.name)
            data = result
        return data

    def do(self, step, data, mark):
        self.job.note("started", step.name)
        try:
            result = step.run(data)
        except Exception as error:
            self.job.note("failed", step.name, why=str(error))
            raise
        self.job.save(step.name, mark, result)
        self.job.note("finished", step.name)
        return result
```

The result is saved before the next step begins. Give each step its own name, because the name is also the file name.

## Pull the plug

We'll use the three steps from Chapter 6, but give the last one a model that loses its connection:

```python
# first_run.py
from dataclasses import replace

from jobs import JobFolder
from review import analyse, discover, recommend
from review_contracts import Request
from saved_pipeline import SavedPipeline


def broken_model(messages, menu):
    raise ConnectionError("the network went down")


unlucky = replace(recommend, model=broken_model)
pipeline = SavedPipeline(JobFolder("jobs/shop"), discover, analyse, unlucky)

try:
    pipeline.run(Request(goal="Make the shop safer"))
except ConnectionError as error:
    print("STOPPED:", error)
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
STOPPED: the network went down
```

That program has ended, and everything in its memory is gone. The second run is a new program:

```python
# second_run.py
from jobs import JobFolder
from review import analyse, discover, recommend
from review_contracts import Request
from saved_pipeline import SavedPipeline

pipeline = SavedPipeline(JobFolder("jobs/shop"), discover, analyse, recommend)
advice = pipeline.run(Request(goal="Make the shop safer"))
print("FIX FIRST:", advice.fix_first, "-", advice.reason)
```

```text
[discover] already done
[analyse] already done
[recommend] receives 85 characters
  round 1: submit_result {'fix_first': 'login.py', 'reason': 'Anyone who can read the code can log in.'}
           Accepted.
FIX FIRST: login.py - Anyone who can read the code can log in.
```

Two steps were skipped, and the third received the same 85 characters as before. We didn't write a special "resume" command, because running the job and resuming it are the same thing.

To see the first run again, delete the `jobs/shop` folder first. Otherwise the program will quite rightly say that the work is done.

## The diary

The results tell you where the job stands. They don't tell you how it got there. That's what `diary.jsonl` is for: one line for each event, added at the end and never changed.

```python
# read_diary.py
import json
from pathlib import Path

for line in Path("jobs/shop/diary.jsonl").read_text(encoding="utf-8").splitlines():
    entry = json.loads(line)
    print(f"{entry['event']:<9} {entry['step']:<10} {entry.get('why', '')}".rstrip())
```

```text
started   discover
finished  discover
started   analyse
finished  analyse
started   recommend
failed    recommend  the network went down
reused    discover
reused    analyse
started   recommend
finished  recommend
```

Each entry also has a time, left out here because yours will differ from mine. Subtract "started" from "finished" and you know which step is slow. If you find "started" with nothing after it, the program was killed before it could write "failed".

The pipeline never reads the diary. You could delete it and still resume. Keep those two jobs apart: the results are for the program, and the diary is for you.

### Play detective after a restart

Run `python first_run.py`, then `python second_run.py`, then `python read_diary.py`. Open `jobs/shop/analyse.json` and find the priority. Compare these possible stops.

| Last thing that happened | What the next run sees | Decision |
| --- | --- | --- |
| A temporary file was written | No matching final page | Run the step |
| The final page replaced the old one, then logging failed | Valid page, no “finished” entry | Reuse and investigate the missing entry |
| A previous version left an incompatible page | The diary says “finished” | Recompute this read-only step |
| A remote service accepted an order, then the connection dropped | No receipt on disk | Check the service before repeating the order |

Try changing just the saved priority to `urgent`. Run `second_run.py` again. Discovery is reused, analysis repeats, and the recommendation can still be reused because the repaired findings match its earlier input. Next change `high` to `low`. This time the edited analysis passes its form. The fingerprint covers inputs, so it provides no assurance that the saved answer is authentic. Keep the directory under your control.

## What the fingerprint can't see

The fingerprint covers a step's instructions and its input. Let's see what that catches. Suppose we change the question, and then suppose we edit `login.py`:

```python
# try_fingerprint.py
from jobs import fingerprint
from review import PROJECT, analyse, discover
from review_contracts import FileList, Request

safer = fingerprint(discover, Request(goal="Make the shop safer"))
faster = fingerprint(discover, Request(goal="Make the shop faster"))
print("New question noticed:", safer != faster)

files = FileList(files=["cart.py", "login.py"])
before = fingerprint(analyse, files)
(PROJECT / "login.py").write_text("PASSWORD = input()\n", encoding="utf-8")
after = fingerprint(analyse, files)
print("Edited file noticed: ", before != after)
```

```text
New question noticed: True
Edited file noticed:  False
```

The input to `analyse` is a list of file *names*. The names didn't change, so neither did the fingerprint, and a resumed job would hand you findings about the old `login.py`. It also won't notice if you switch to another model or rewrite a tool.

This is the price of keeping anything: it can go out of date. You can put more into the fingerprint, as Exercise 2 does. Or you can keep a simple habit and use a new folder for each new job. Resume the job you were doing, and don't treat last month's folder as fresh.

## Doorbells and light switches

There's one more trap, and it has nothing to do with files. Suppose a step sends an email. It sends it, and the program dies before the result is saved. On the next run there's no saved result, so the step runs again, and your customer gets the email twice.

Saving first doesn't help. If the program then dies before sending, the record says "done" and no email was sent.

Compare a doorbell with a light switch marked *on* and *off*. Press the doorbell twice and it rings twice. Put the switch to *on* twice and the light is simply on. Actions like the switch are safe to repeat, and engineers call them **idempotent**.

```python
from pathlib import Path

report = Path("report.txt")
report.unlink(missing_ok=True)

for _ in range(2):  # the step runs, the program dies, the step runs again
    with report.open("a") as file:
        file.write("Fix login.py. ")
print("Doorbell:", report.read_text())

for _ in range(2):
    report.write_text("Fix login.py. ")
print("Switch:  ", report.read_text())
```

```text
Doorbell: Fix login.py. Fix login.py. 
Switch:   Fix login.py. 
```

Where you can, make every step a light switch. Write the whole file instead of adding to it. When you can't, as with an email or a payment, put that action in a small step of its own, near the end, and have a person approve it. Some services also let you send an order number with a request, and ignore a second request with the same number.

## Be careful what you keep

Saved results contain whatever the tools read. Ours says exactly where to find a password. Keep the `jobs` folder out of Git, don't send it to people without looking inside, and delete it when the job is finished.

## See it full size: Task Operator

Task Operator is a chat, so its state is the conversation. `cli/chat.py` keeps it in a list called `history`, and that list lives in memory. Type `/exit` and it's gone.

It does take care of one thing we've met in this chapter. If a turn fails halfway, the half-finished turn mustn't be left behind:

```python
# From task_operator/cli/chat.py
turn_start = len(history)
try:
    run = react_loop(line, client=client, history=history, registry=registry)
except KeyboardInterrupt:
    # Drop the half-finished turn: a tool call without its result
    # would make the next request invalid.
    del history[turn_start:]
```

This is the half-written file again, in a different place. The chat remembers where the turn began, and if you interrupt it, or the API reports an error, it goes back to there.

Saving `history` to a file would let a chat continue tomorrow. There's one catch to expect: the model's replies in that list are objects from the `anthropic` package, so `json.dumps` refuses them. Each block has to be turned into a dictionary first, with `model_dump`.

## Try it

1. Change the goal in `second_run.py` to "Make the shop faster" and run it again. Which steps run? Can you explain why the later ones don't?
2. Make `analyse` notice when a file has been edited.
3. Add a way to stop on purpose after `analyse`, so that a person can read the findings before `recommend` begins.

<details>
<summary>What you should find</summary>

1. Only `discover`. It has a new question, so it runs again, but it returns the same list of files. The input to `analyse` is therefore the same as before, and so are the fingerprints that follow. Work is repeated only as far as something has changed. Notice what this means, though: `analyse` never sees the goal. If it should matter there, put it in `FileList`.
2. Put a fingerprint of each file's contents into the forms. `discover` would return names and fingerprints, with the fingerprints worked out by your code and not by the model. You must also make sure that `discover` itself runs every time.
3. Raise an exception, or return early, after the chosen step. Nothing else is needed. The findings are in `jobs/shop/analyse.json`, and running the job again carries on from there. The person can even correct the findings before continuing, and the contract will check their edits too.

</details>

## Where you've got to

In this sequential example, an ordinary interruption costs at most the current step if the earlier pages remain intact and their inputs still match. What it keeps is small and checked, and you can open it in a text editor.

It still learns nothing from one job to the next. Review the same shop next month and the agent won't know that it has seen it before, or that you told it last time to ignore the test files. Remembering across jobs is called **memory**. It raises a harder question than this chapter did: out of everything that ever happened, what is worth bringing up now?

---

[← Chapter 6: Jobs too big for one conversation](06-bigger-jobs.md) · [Study guide](README.md) · [Chapter 8: What to remember →](08-what-to-remember.md)
