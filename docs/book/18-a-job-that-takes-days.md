# Chapter 18: A job that takes days

*Book chapter 21 · PDF pages 331–346*

Resume one batch at a time without losing work.

**Practice**  `python try_sessions.py` four times in the same folder · [Get the files](README.md#practice-files)

You have 120 recipes to check and time to inspect only five each morning. On Friday a manager must approve the list before you publish it. What would happen if you restarted the program on Saturday?

Chapter 7 saved a completed step. Now we need to know **which job** is continuing, which small items are done, which decision is pending and which inputs those decisions cover.

## Three different lifetimes

* A **workflow** is the whole job, from receiving the recipes to producing the final approved list.
* A **session** is one launch of the program. It can stop after five items, at a spending limit or while waiting for a decision.
* A **phase** is a unit of work with a clear result, such as making an inventory, inspecting it or preparing a report. One phase can span many sessions.

For 120 items at five per session the inspections take at least 24 sessions. Saving only at the end of inspection would make a five-item limit useless. Checkpoint each item, then record phase completion once the whole inventory is covered.

## Make a save point you can interrupt

This lab uses five recipes and a batch of two. We store the small report for each recipe under a stable ID and compare its source text on every launch. A real workflow might store an input version and a link to a larger artifact.

```python
# try_sessions.py
import json
import os
from pathlib import Path

recipes = {"A": "bread", "B": "cake", "C": "roll", "D": "pie", "E": "bun"}
save = Path("recipe-job.json")


def checkpoint(state):
    temp = save.with_suffix(".tmp")
    temp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    os.replace(temp, save)


def session(limit=2):
    state = json.loads(save.read_text(encoding="utf-8")) if save.exists() else {
        "version": 1, "done": {}, "phase": "inspect"
    }
    if state["version"] != 1:
        raise ValueError("Unsupported job version")
    done = state["done"]
    pending = [key for key, text in recipes.items()
               if done.get(key, {}).get("source") != text]
    for key in pending[:limit]:
        text = recipes[key]
        done[key] = {"source": text, "letters": len(text)}
        state["phase"] = "inspect"
        checkpoint(state)
        print("saved", key)
    state["phase"] = "inspect" if len(pending) > limit else "waiting for review"
    checkpoint(state)
    print(state["phase"])
    if state["phase"] == "waiting for review":
        print({key: done[key]["letters"] for key in recipes})


if __name__ == "__main__":
    session()
```

Run `python try_sessions.py` **four times in the same folder**. Before every run, predict which keys will be printed.

| Launch | New work | End state |
| --- | --- | --- |
| 1 | A and B | inspect |
| 2 | C and D | inspect |
| 3 | E | waiting for review |
| 4 | Nothing | waiting for review |

The fourth launch is important. Time passing doesn't grant approval. The program deliberately stops at a reviewable list. There is no publishing tool.

### Test recovery

In a new practice folder, insert `raise SystemExit("stopped")` immediately after `print("saved", key)`. Run once. Open `recipe-job.json` and check that A exists. Remove the deliberate interruption and run again. You should get B and C. If the stop came before the save, A would be repeated. Counting letters twice is harmless.

Once the job finishes, change B from `cake` to `cupcake`. Only B should run. Its count becomes seven. A decision about the old list cannot approve the new one. Compare the full proposed list at approval time, as Chapter 12 did for edits.

## What makes a retry safe?

An **idempotent** operation has the same intended effect if performed again. Setting the report for recipe B to seven is idempotent. Adding seven to a running total is not. Derive the total from saved per-item results whenever possible.

Imagine sending a notification after approval. Give that operation a stable identity such as job 42, publish, revision 3. Attempt 2 must reuse the same identity as attempt 1. If the receiving service supports duplicate suppression, it can return the existing receipt. If it doesn't, a local file alone cannot settle whether a timed-out request took effect. Pause and reconcile with the remote record.

## What the small program leaves out

The example has one writer and trusts well-formed saved entries. For real jobs validate every checkpoint as in Chapter 7. Keep a job ID, original goal, input inventory, version of the processing rules, current phase, attempts, last failure and approval record. If the counting rule changes, the old source text alone is no longer a sufficient key. Retire removed items and invalidate decisions that relied on them.

Keep the handoff between phases small. The planner may need five issue IDs and their dependencies. It rarely needs every original recipe or every tool message. Separate the plan, results and approval records so a worker can't accidentally replace somebody else's decision.

**Try it.** Write a status command that loads the file without inspecting anything. It should tell you which items still match their sources and which need work. Compare your answer with the next real launch. A useful status command never spends a model call.

---

[← Chapter 17: Who can do what?](17-who-can-do-what.md) · [Study guide](README.md) · [Chapter 19: Give the agent a map of the code →](19-a-map-of-the-code.md)
