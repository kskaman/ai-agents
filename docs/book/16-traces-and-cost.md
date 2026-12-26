# Chapter 16: Follow a run and its cost

*Book chapters 17, 18 · PDF pages 265–278, 279–296*

Explain why two similar jobs cost different amounts.

**Practice**  `python try_trace.py` · [Get the files](README.md#practice-files)

Monday's report costs twice as much as Friday's. Both reports contain one line. Did the model get expensive, did we read more files, or did we ask the same question twice?

A **log** is a record of events. A **trace** connects events that belong to one job, even when other jobs are running at the same time. A **metric** is a number you can compare across jobs, such as seconds per file or the fraction of calls rejected by validation.

## Start with a question the trace should answer

Imagine Friday's agent reports that a price can go negative. Monday's agent says nothing about it. Read the records in order.

| Event | Friday | Monday |
| --- | --- | --- |
| Collect | orders.py and main.py | orders.py and main.py |
| Search | Looked for `total(` | Looked for `discount` |
| Observation | Found a call to total | Found a line limiting the discount |
| Decision | Reported a possible problem | Submitted an empty list |
| Validation | Accepted | Accepted |

The first difference is the search, even though both reports passed validation. Inspect whether every caller really limits the discount. A trace tells you **where to look**. It can't establish that Monday's conclusion is right.

A useful event includes a run ID, step, attempt, start or finish time, outcome and a link to the preceding action. For tool results use the request ID from Chapter 3. For a model call record the model, prompt version, usage and duration. Record checkpoint hits, retries and rejected submissions too. Otherwise an apparently slow model call might really be three short calls and a minute of waiting.

## Work through a small bill

These rates are invented. Replace them only when doing your own accounting. A rate of 2 means $2 per million tokens. We deliberately mix the rows of two jobs to show why grouping matters.

```python
# try_trace.py
from collections import defaultdict

# run, step, outcome, input tokens, output tokens, elapsed milliseconds
events = [
    ("Fri", "inspect", "ok",       2000, 300, 900),
    ("Mon", "inspect", "rejected", 2000, 300, 900),
    ("Fri", "rank",    "ok",        500, 100, 300),
    ("Mon", "inspect", "ok",       3000, 300, 950),
    ("Mon", "rank",    "ok",        500, 100, 300),
]

totals = defaultdict(int)
elapsed = defaultdict(int)
for run, step, outcome, incoming, outgoing, ms in events:
    microdollars = 2 * incoming + 10 * outgoing
    totals[run] += microdollars
    elapsed[run] += ms
    print(run, step, outcome, microdollars)
for run, cost in totals.items():
    print(run, f"${cost / 1_000_000:.4f}", elapsed[run], "ms")
```

Run `python try_trace.py`. Friday costs $0.0090 for 1,200 ms and Monday $0.0180 for 2,150 ms. The rejected inspection still cost $0.0070. The next inspection cost $0.0090 because it carried a longer conversation. Each token costs a whole number of millionths of a dollar in this example, so we can sum integers before formatting.

Our calls were sequential. With concurrent workers, adding every duration gives worker time. To measure how long the user waited, compare the first start with the final finish. Include time spent queued and asleep.

### Turn the printout into an investigation

1. Change Monday's second inspection from 3,000 input tokens to 2,000. Predict a saving of $0.0020.
2. Restore the input and remove the rejected row to simulate preventing the mistake. Predict $0.0110 for the remaining two calls. The second call is still large, so this is only a comparison of rows.
3. Give Friday's ranker 1,000 extra output tokens. Friday now costs $0.0190. A short-looking final report can hide a long intermediate response.

Keep the original trace. Change a copy for each experiment. Real incident reports should separate observed usage from estimates.

## Decide what to optimize

| If the trace shows | First experiment | Quality check |
| --- | --- | --- |
| Repeated unchanged instructions | Keep a stable prefix if your service supports prompt caching | Compare charged usage and answers |
| Identical read-only jobs | Reuse a checked answer for the same version and scope | Edit one source and prove the cache misses |
| Thousands of search hits | Return counts and a few relevant lines with a way to request more | Check whether a late match can still be found |
| Easy sorting consumes model calls | Sort in code or route simple work to a cheaper model | Run Chapter 13's exam, including hard cases |
| Many expensive repairs | Inspect recurring validation errors and improve the form description | Check both first-try success and final accuracy |

Prompt caching can reduce the price of processing repeated input while still generating a new answer. Response caching returns a previous answer and skips generation. Do not let a cache cross users or projects without checking access. Local inference also has costs, including machine time, maintenance and evaluation. On a subscription, time, usage limits and human review still matter.

**Measure cost per successful job.** Ten attempts cost $1 and just five produce usable reports. That's $0.20 per useful report. A different model costs $1.50 for ten attempts and produces ten useful reports. It costs $0.15 per useful report. Which would you pick if the second takes twice as long and the report is needed before checkout opens?

## Decide what to keep

Sample raw prompts can help reproduce a bug, but they may include private source or user text. Start with IDs, sizes, outcomes and timings. For a difficult failure use a restricted, redacted fixture and set a retention period. Chapter 13's replay can check a corrected shell against that fixture. A fresh run is still needed to measure a new model.

One more distinction matters. Debugging asks why the answer changed. An audit asks who was allowed to do what and who approved it. A trace can help with both, but the answers need different records.

---

[← Chapter 15: When to stop retrying](15-when-to-stop-retrying.md) · [Study guide](README.md) · [Chapter 17: Who can do what? →](17-who-can-do-what.md)
