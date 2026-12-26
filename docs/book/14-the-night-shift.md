# Chapter 14: The night shift

*Book chapters 16, 17, 18, 21 · PDF pages 249–264, 265–278, 279–296, 331–346*

Diagnose a missed run and account for its cost.

**Practice**  `python try_patient.py` → `python bakery_week.py` → `python read_log.py` · [Get the files](README.md#practice-files)

A small hotel hires a night porter. On the first morning the owner comes down and finds the desk empty and no message. Did the night go well? Did the porter leave at ten past two, when the boiler burst? Did the porter come at all?

An empty desk looks the same in all three cases.

So far you've been sitting beside your agent. When the network failed you saw it, and you ran the program again. When the limit was reached you read the message. At two in the morning nobody is there to do any of that. This chapter gives the reviewer what a good night porter has: some patience, an allowance, and the habit of leaving a note.

## Who deals with it?

Start with a list again. What can go wrong in the night, and who should deal with it?

| What happens | Who deals with it |
| --- | --- |
| The network fails for a minute | The program. Wait, and try again |
| The model can't finish one file | The program does the others. You hear about that file |
| Tonight's limit is used up | Nobody. It carries on tomorrow |
| This month's money is used up | You |
| The API key no longer works | You |
| It never started | You, but it can't tell you |

Trying again helps with the first and is useless for the fifth. A wrong key will be just as wrong in ten minutes. And the last row needs something outside the program altogether, because a program that isn't running can't report that it isn't running.

![Each night the shift starts by writing a note that says "running". It then works within its limits, waiting out short network failures. At the end it replaces the note with done, paused or needs you. In the morning a separate check reads the note, and an old note or one that still says "running" also means it needs you.](images/ch14-night-shift.svg)

## Patience

A failure that may cure itself deserves another try. Trying again *at once*, though, is like pressing a doorbell forty times: if the service is overloaded, you're now part of the load. So wait, and wait longer each time.

A model is anything we can call with messages and a menu, so this goes in front of it, like the meter in Chapter 9:

```python
# patient.py
import time


class Patient:
    """Tries again after a failure that may pass. Any other failure goes straight up."""

    def __init__(self, model, temporary, waits=(10, 60, 600), sleep=time.sleep):
        self.model = model
        self.temporary = temporary
        self.waits = waits
        self.sleep = sleep

    def __call__(self, messages, menu):
        for wait in self.waits:
            try:
                return self.model(messages, menu)
            except self.temporary as error:
                print(f"  {type(error).__name__}: {error}. Waiting {wait} seconds.")
                self.sleep(wait)
        return self.model(messages, menu)  # the last try. If it fails, so do we
```

```python
# try_patient.py
from patient import Patient


def network_down(messages, menu):
    raise ConnectionError("no network")


def wrong_key(messages, menu):
    raise PermissionError("the key was refused")


for model in (network_down, wrong_key):
    try:
        Patient(model, ConnectionError, sleep=lambda seconds: None)([], [])
    except Exception as error:
        print("GAVE UP:", error)
```

```text
  ConnectionError: no network. Waiting 10 seconds.
  ConnectionError: no network. Waiting 60 seconds.
  ConnectionError: no network. Waiting 600 seconds.
GAVE UP: no network
GAVE UP: the key was refused
```

The wrong key wasn't tried twice. You have to list what counts as temporary, and everything else is taken seriously. If you did it the other way round, every new kind of mistake would cost you eleven minutes of hopeful waiting.

(We pass in `sleep` so that a test needn't wait eleven minutes to find this out.)

## An allowance

Our meter counts calls and starts from zero every time. That's a good limit for one bad night. But thirty nights, each just inside the limit, can still add up to a bill you didn't expect. And calls aren't all the same size.

So we need an account book that lasts from one night to the next, and it should be kept in money. Each time the service replies, it says how many tokens it read and how many it wrote. The price list gives a price for a million of each. The rest is multiplication:

```python
# ledger.py
import json
from datetime import datetime
from pathlib import Path


class MonthSpent(Exception):
    pass


class Ledger:
    """What the agent has spent. One line for each call, kept from night to night."""

    def __init__(self, path, dollars_a_month, price_in, price_out, clock=datetime.now):
        self.path = Path(path)
        self.limit = dollars_a_month
        self.price_in = price_in  # dollars for a million tokens
        self.price_out = price_out
        self.clock = clock

    def spent(self):
        """Dollars spent this month."""
        if not self.path.exists():
            return 0.0
        month = self.clock().strftime("%Y-%m")
        lines = [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines()]
        return sum(line["dollars"] for line in lines if line["time"].startswith(month))

    def check(self):
        if self.spent() >= self.limit:
            raise MonthSpent(f"this month's ${self.limit:.2f} has been spent")

    def charge(self, tokens_in, tokens_out):
        dollars = (tokens_in * self.price_in + tokens_out * self.price_out) / 1_000_000
        line = {"time": self.clock().isoformat(timespec="seconds"), "in": tokens_in,
                "out": tokens_out, "dollars": dollars}
        with open(self.path, "a", encoding="utf-8") as book:
            book.write(json.dumps(line) + "\n")
```

Compare it with `JobFolder.load`, which treats a damaged file as if it weren't there. That was right for saved work, because the worst that could happen was doing a step again. Here it would be wrong. If the account book can't be read, "nothing spent so far" is a dangerous guess, so we let the error stop the program.

This is a warning threshold. We check before a call, and we only learn the price afterwards, so one expensive call can overshoot it by a lot. If several workers share the book, as in Chapter 11, several calls may. And it only knows about calls that got a reply. If the service lets you set a spending limit on your account, set that too. It still works when your program has a mistake in it.

### Check the bill yourself

For the invented prices below, 2,000 input tokens at $1 per million cost $0.002. A reply of 300 tokens at $5 per million costs $0.0015. Add them and multiply by four successful replies to get Monday's $0.0140. Now double the input. Each reply costs $0.0055, so a $0.01 allowance is already exceeded after two replies.

There are three different counters. In `Meter(Patient(on_account, ...), limit=20)`, a single turn can attempt the network four times. Monday has four turns, six attempts and four recorded replies. Putting the meter **inside** `Patient` would cap attempts instead. If many machines retry together, add a small random delay, called jitter, to spread the load. Keep a separate deadline for the whole job.

## One bad file

Look back at `review` in Chapter 9. If one file defeats the model, the whole job stops. When you were there, that was fine. Left alone, it's a trap. Suppose `login.py` is the troublesome one. Each night the program starts, trips over `login.py`, and stops. The files after it are never read, not in a year.

So at night we go around it, and say so:

```python
# night_review.py
from agent import NoValidAnswer
from reviewer import collect, inspect, numbered, rank, write_report


def night_review(folder, model, job, memory, today):
    """Like review(), but one difficult file doesn't stop the others."""
    files, left_out = collect(folder)
    read, found, troubles = [], [], []
    for file in files:
        try:
            found += inspect(file, files, model, job)
            read.append(file)
        except NoValidAnswer as error:  # the file exhausted its rounds
            troubles.append(f"{file.name} ({error})")
    found, reason = rank(numbered(found), model, job, memory, today)
    gaps = left_out + troubles
    return write_report(read, gaps, found, reason), gaps
```

We catch only `NoValidAnswer` from Chapter 5. A general `RuntimeError` could hide a bug. A file skipped for length or decoding also needs to appear in the morning warning. That's what our loop raises when it runs out of rounds, and it concerns one file. If the network is gone or the money is spent, the next file will fare no better, so those errors aren't caught here. They end the shift.

## The note on the desk

Now the shift itself. Write the first note as early as possible. If the process never starts or the disk fails, a separate check must notice that there's no fresh note.

```python
# night.py
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

from meter import OutOfBudget


def leave_note(folder, started, status, message):
    note = {"started": started.isoformat(timespec="seconds"), "status": status, "message": message}
    temporary = folder / "note.tmp"
    temporary.write_text(json.dumps(note), encoding="utf-8")
    os.replace(temporary, folder / "note.json")


def night_shift(folder, work, clock=datetime.now):
    """Do work() once, and leave a note that says how it went."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    lock = folder / "running.lock"
    try:
        lock.open("x").close()  # fails if the file is already there
    except FileExistsError:
        print("Another shift is still running.")
        return
    try:
        started = clock()
        leave_note(folder, started, "running", "")
        try:
            report, troubles = work()
        except OutOfBudget as error:
            leave_note(folder, started, "paused", str(error))
        except Exception as error:
            leave_note(folder, started, "needs you", f"{type(error).__name__}: {error}")
        else:
            page = folder / "report.txt"
            same = page.exists() and page.read_text(encoding="utf-8") == report
            page.write_text(report, encoding="utf-8")
            message = "Same report as last time." if same else "There's a new report."
            if troubles:
                leave_note(folder, started, "needs you", f"{message} Not read: {'; '.join(troubles)}")
            else:
                leave_note(folder, started, "done", message)
    finally:
        lock.unlink()


def morning(folder, now, longest_gap=timedelta(hours=26)):
    """What a person should be told. Run this from somewhere else."""
    try:
        note = json.loads((Path(folder) / "note.json").read_text(encoding="utf-8"))
        started = datetime.fromisoformat(note["started"])
        if note["status"] not in ("running", "paused", "needs you", "done"):
            raise ValueError("Unknown status")
        if not isinstance(note["message"], str) or started > now:
            raise ValueError("Bad message or future date")
    except (OSError, ValueError, KeyError, TypeError):
        return "NEEDS YOU: there's no note that I can read."
    when = started.strftime("%a %H:%M")
    if now - started > longest_gap:
        return f"NEEDS YOU: nothing has started since {when}."
    if note["status"] == "running":
        return f"NEEDS YOU: it started on {when} and hasn't finished."
    return f"{note['status'].upper()}: {note['message']}"
```

**It writes the note first.** Before doing any work it writes "running". If the power fails at ten past two, no code of ours will run to say so. But the note will still say "running" at breakfast, and that tells you.

**Only one shift at a time.** If tonight's job is still going when tomorrow's begins, two agents would share one job folder. Opening a file with `"x"` means "create it, and fail if it exists". The computer does both in one go, so there's no gap for a second program to slip through, which was the trouble in Chapter 11. After a power cut the lock is left behind, and every later shift will turn away. That's a nuisance on purpose. The check in the morning will tell you, and you can look at what happened before you delete `running.lock` and let it go on.

**It says when nothing has changed.** If you get the same two problems every morning, by Thursday you'll have stopped reading them. "Same report as last time" takes a second to read, and leaves your attention for the day it says something else.

**It catches every `Exception`.** I'd normally warn you against that, because it hides mistakes. Here it's the outermost layer, and it does the opposite: it carries the mistake to a person.

## A week at the bakery

Let's live through one, with a clock we set ourselves. At night everything the program prints goes into a file, since nobody is there to read it. In the morning we see one line:

```python
# bakery_week.py
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path

from bakery import SHOP, set_up
from jobs import JobFolder
from ledger import Ledger
from memory import Memory
from meter import Meter
from night import morning, night_shift
from night_review import night_review
from patient import Patient
from pretend import PretendModel, asks, says


def night(day, *replies):
    """One night in January 2027. A reply that is an exception gets raised."""
    clock = lambda: datetime(2027, 1, day, 2, 0)
    ledger = Ledger("night/ledger.jsonl", 5.00, price_in=1.00, price_out=5.00, clock=clock)
    pretend = PretendModel(*replies)

    def on_account(messages, menu):
        ledger.check()
        reply = pretend(messages, menu)
        if isinstance(reply, Exception):
            raise reply
        ledger.charge(2000, 300)  # invented
        return reply

    patient = Patient(on_account, ConnectionError, sleep=lambda seconds: None)
    model = Meter(patient, limit=20)

    def work():
        return night_review(SHOP, model, JobFolder("jobs/bakery_nights"),
                            Memory("bakery_cards.json"), clock().date())

    with open("night/log.txt", "a", encoding="utf-8") as log, redirect_stdout(log):
        night_shift("night", work, clock)
    breakfast(day)
    print(f"      Calls: {model.calls}. ${ledger.spent():.4f} spent this month.")


def breakfast(day):
    now = datetime(2027, 1, day, 8, 0)
    print(f"{now:%a}   {morning('night', now)}")


set_up()
Path("night").mkdir(exist_ok=True)
nothing = [asks("n", "submit_result", problems=[])]
password = [asks("a", "submit_result", problems=[
    {"quote": 'PASSWORD = "letmein"', "problem": "Password in the code", "priority": "high"}])]
only_one = [asks("r", "submit_result", numbers=[1], reason="It's the only one.")]

night(11, password, ConnectionError("no network"), ConnectionError("no network"), nothing, nothing, only_one)
night(12)
(SHOP / "orders.py").write_text(
    "def total(prices, discount):\n    return round(sum(prices) - discount, 2)\n", encoding="utf-8")
night(13, *[[says("Let me think about it.")]] * 10)
night(14, PermissionError("the key was refused"))
breakfast(15)  # somebody switched the computer off on Thursday evening
```

```text
Mon   DONE: There's a new report.
      Calls: 4. $0.0140 spent this month.
Tue   DONE: Same report as last time.
      Calls: 0. $0.0140 spent this month.
Wed   NEEDS YOU: There's a new report. Not read: orders.py (No valid answer after 10 rounds.)
      Calls: 10. $0.0490 spent this month.
Thu   NEEDS YOU: PermissionError: the key was refused
      Calls: 1. $0.0490 spent this month.
Fri   NEEDS YOU: nothing has started since Thu 02:00.
```

On Monday the network failed twice and nobody was woken. The log has it, if you ever want to know:

```python
# read_log.py
from pathlib import Path

for line in Path("night/log.txt").read_text(encoding="utf-8").splitlines():
    if "Waiting" in line:
        print(line.strip())
```

```text
ConnectionError: no network. Waiting 10 seconds.
ConnectionError: no network. Waiting 60 seconds.
```

On Tuesday nothing had changed, so nothing was paid for. On Wednesday someone edited `orders.py`, and the model talked for ten rounds without filling in the form. The other files are in the report all the same. (It will try `orders.py` again every night, for up to ten calls each time, until somebody deals with it. That's another reason to tell you.) On Thursday the key had expired.

And on Friday nothing ran at all. That's the morning that matters most, because no program was there to complain. The one that spoke up was `morning`, and all it did was look at a date.

### Read a failure from the outside in

Run `python bakery_week.py` once in a fresh practice folder. It advances a pretend clock. It doesn't start a scheduler. Look at Wednesday before reading the solution.

1. Open `night/note.json`. Only the last shift is there. Which other file can tell you about Wednesday?
2. Search `jobs/bakery_nights/diary.jsonl` for a failed orders inspection. Find the reason and compare it with the ten missing submissions.
3. Open `night/report.txt`. Thursday failed before replacing the report. Does its existence prove Thursday succeeded?

<details>
<summary>What happened to the week</summary>

The diary records step events and the ledger records charged replies. The diary uses your computer's real clock while this exercise sets a fictional clock for the note and ledger. Follow the event sequence and step names. Wednesday's ten attempts added $0.0350 to Monday's $0.0140. The remaining report is Wednesday's partial result. Thursday's permission error is in the note, and Friday's warning comes from the age of that note. Save a run identifier in every record if you need to join these files reliably.

</details>

## Silence isn't good news

This is why `morning` must run somewhere else. If the same scheduler starts both, one fault stops both, and you'll take the silence for a quiet night.

The simplest arrangement is a person with a habit: run the check when you sit down with your coffee. If you'd like to be told instead, let another machine read the note and send you the line *every* day, including the good days. A message that comes only when something is wrong can't be told apart from a messenger who has died. You'll notice when the daily one is missing.

Keep that message to one line. When you want to know more, there are three places to look, each for a different question:

| You want to know | Look in |
| --- | --- |
| Do I have to do anything? | The note |
| What did it spend, and when? | `ledger.jsonl` |
| What exactly happened? | `log.txt`, and the job's `diary.jsonl` |

Should it ever wake you? Only if waiting until morning would do harm *and* you could do something about it at two o'clock. For a code reviewer, never. As in Chapter 12, a warning that turns out not to matter costs you some of the attention you'll need for the next one.

## Don't approve things in advance

You may be tempted to let the night shift make repairs too. Who will it ask?

Nobody, so it mustn't make them. The tempting line is `ask=lambda edit, change: True`, and it throws away the whole of Chapter 12. Do the opposite, and let the night's `ask` always say no. The proposals are saved in the job folder as they're made. When you run `repair` in the morning with the real question, it shows you each change without another call to the model. The slow part was done while you slept, and the deciding is still yours.

You have already given one permission in advance, perhaps without noticing. In Chapter 9 the program asked before it sent your code to the model. At night it can't ask, so scheduling it means saying yes for every file that will *ever* be in that folder. Point it at a folder where that's true.

## Set it going

For real use you need a model that keeps the account. The two prices are left for you to fill in, from today's price list:

```python
# night_model.py
import os
import anthropic

client = anthropic.Anthropic(max_retries=0, timeout=60.0)

TEMPORARY = (anthropic.APIConnectionError, anthropic.RateLimitError,
             anthropic.InternalServerError)


def claude_on_account(ledger):
    def model(messages, menu):
        ledger.check()
        response = client.messages.create(
            model=os.environ["ANTHROPIC_MODEL"],
            max_tokens=2000,
            system="Use the tools to find facts. Finish by calling submit_result.",
            tools=menu,
            messages=messages,
        )
        ledger.charge(response.usage.input_tokens, response.usage.output_tokens)
        if response.stop_reason not in ("tool_use", "end_turn"):
            raise RuntimeError(f"The model stopped early: {response.stop_reason}")
        return response.content

    return model
```

We record usage even when the reply is unusable. The live example sets a request timeout and disables automatic client retries so `Patient` owns the retry schedule. Configure both `ANTHROPIC_MODEL` and `ANTHROPIC_API_KEY` as in Chapter 5. The two-rate ledger is an estimate. Check additional usage categories against actual billing before relying on it.

```python
# tonight.py
import os
import sys
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

PRICE_IN = None  # dollars for a million tokens read: look it up
PRICE_OUT = None  # dollars for a million tokens written

project = Path(sys.argv[1]).resolve()
os.chdir(Path(__file__).resolve().parent)  # a scheduler may start us anywhere


def work():
    from jobs import JobFolder
    from ledger import Ledger
    from memory import Memory
    from meter import Meter
    from night_model import TEMPORARY, claude_on_account
    from night_review import night_review
    from patient import Patient

    if not project.is_dir():
        raise FileNotFoundError(f"there's no folder {project}")
    ledger = Ledger("night/ledger.jsonl", 5.00, PRICE_IN, PRICE_OUT)
    model = Meter(Patient(claude_on_account(ledger), TEMPORARY), limit=50)
    return night_review(project, model, JobFolder(f"jobs/{project.name}"),
                        Memory("cards.json"), date.today())


if __name__ == "__main__":
    from night import night_shift

    if PRICE_IN is None or PRICE_OUT is None:
        sys.exit("Fill in the two prices first.")
    Path("night").mkdir(exist_ok=True)
    with open("night/log.txt", "a", encoding="utf-8") as log, redirect_stdout(log):
        night_shift("night", work)
```

```python
# breakfast.py
from datetime import datetime
from pathlib import Path

from night import morning

print(morning(Path(__file__).resolve().parent / "night", datetime.now()))
```

Most of the imports are inside `work`. That looks odd, and it's deliberate. If a package is missing one night, the import fails inside the shift, and the note says so. At the top of the file it would fail before there was any note.

**Run it by hand first**, on a small folder. It prints nothing, because everything goes into `night/log.txt`. Run `breakfast.py`, then read `night/report.txt`. If that looks right, ask your computer to do it every night at two. On Linux or a Mac, run `crontab -e` and add one line:

```bash
0 2 * * * /full/path/python /full/path/tonight.py /full/path/project
```

On Windows, use Task Scheduler: make a task that runs daily, and give it the full path of `python.exe`, with `tonight.py` and the project's folder as its arguments.

Three things go wrong on nearly everyone's first night. The scheduler doesn't know your usual folder, so write every path in full. It may not have your `ANTHROPIC_API_KEY` either, because that was set in *your* terminal. And a sleeping laptop runs nothing at two in the morning. The check at breakfast catches all three.

Remember that `log.txt` contains pieces of your code, and that it grows. Keep it private, and empty it now and then.

## See it full size: Task Operator

Task Operator works the day shift. It's a chat, so there's always a person at the desk. When a call fails, it prints the error and waits for your next line, which is just what you'd want there. At night it would be the empty desk of our story.

It does have the limits that belong to a single turn: at most ten rounds, unless you set another number, and a time limit on every shell command. It has no account book. The number of tokens comes back with each reply, and nobody writes it down. Of everything in this chapter, that would be the first thing to add, and it would be useful in a chat too.

## Try it

1. Set the ledger's limit in `bakery_week.py` to $0.01 and run the week again in an empty folder. What does Monday's note say? Will Tuesday's be any different?
2. Make `work` in `bakery_week.py` raise `KeyboardInterrupt`, which is what Ctrl+C does. What does the note say afterwards, and is the lock still there?
3. The reviewer has a blind spot that we met in Chapter 9: a saved result doesn't notice when *another* file changes. At night nobody will think of it. What would you do?

<details>
<summary>What you should find</summary>

1. It needs you: this month's $0.01 has been spent. Each call costs $0.0035, so three calls get through, and the third goes slightly over. Tuesday says the same, and so will every night until February, or until you raise the limit. That's why it says "needs you", while an ordinary nightly limit only says "paused".
2. The note still says "running", because `KeyboardInterrupt` isn't an `Exception` and our `except` lets it pass. The lock is gone, because `finally` runs whatever happens. So the check says that it didn't finish, which is true, and the next shift can start.
3. Use a new job folder now and then. If you put the week's number in the folder's name, everything is read afresh once a week. It costs one full review a week, which you can work out from the ledger.

</details>

## Where you've got to

Think back to the person in the locked room. They haven't changed since the first page. Notes go in and notes come out, and they still can't see out of the window or remember yesterday.

Everything you've built is on your side of the door: a loop that carries the notes, forms that must be filled in, a fence, saved work, a box of cards, a second pair of eyes, a question before anything is changed, tests, and now somebody who can be left alone at night. Take away any one of them and you know what would go wrong, because you've seen it go wrong.

That's what this guide set out to teach. New models will come along, better read than this one. You can put them behind the same door.

Before the next lesson, sketch a small agent you need. Begin as we did, with a sheet of paper and two columns: what has an exact rule, and what doesn't. Write the first column yourself. Give the second to the model, make it show you its evidence, and decide in advance what it must never do. Then watch what goes wrong, and turn each failure into a check.

The next lessons take this design further. Start with the night shift's first problem. If every file is failing because the same service is down, should we really retry every file?

---

[← Chapter 13: Testing something that varies](13-testing-something-that-varies.md) · [Study guide](README.md) · [Chapter 15: When to stop retrying →](15-when-to-stop-retrying.md)
