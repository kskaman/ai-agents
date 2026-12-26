# Chapter 15: When to stop retrying

*Book chapter 16 · PDF pages 249–264*

Pause an unhealthy service and test its recovery.

**Practice**  `python try_breaker.py` · [Get the files](README.md#practice-files)

The first stall at the market times out. Then the second. Each has its own retry loop, so eight stalls could make 32 attempts while the service is down. Every worker is doing exactly what we asked. The whole system is making the problem worse.

Chapter 14 gave one call patience. Now give the **whole service** a memory of recent failures.

## Diagnose before repeating

| What you observe | What could change on another try? | What to do |
| --- | --- | --- |
| Connection failed during a read | The connection might recover | Wait, retry within a deadline |
| A form says priority is “urgent” | The model can use a correction | Return the allowed choices and limit repairs |
| A reader asks for the same absent file three times | Nothing unless it learns the right name | Show the file list once, then stop if it repeats |
| The folder is outside the allowed area | No change in permission | Refuse |
| Sending an order timed out | The order might already exist | Look for a receipt before sending again |
| Every stall is timing out | The shared service needs time | Stop sending work there temporarily |

A successful network response can contain a bad form. A valid form can still answer the wrong question. Count these failures separately. Switching to a backup service because your own schema has a typo only gives you two services that fail.

### Decide how long to wait

Increasing the delay after each failure is **backoff**. If the first wait is two seconds and you double it after each failure, four attempts can involve waits of 2, 4 and 8 seconds. That's 14 seconds before counting any network time. With a five-second timeout on each attempt, a completely unresponsive service might consume about 34 seconds. A customer waiting at the till and a nightly review deserve different budgets.

For an invalid form, waiting alone teaches the model nothing. Send the specific error and count that as a repair attempt. For a temporary connection problem, keep the same request, wait and try again within the budget. For an unsafe action, stop at the permission check.

## Build a circuit breaker

A circuit breaker has three states. **Closed** lets calls through. **Open** refuses them quickly. **Half-open** lets a trial call through after a pause. If the trial succeeds, close the circuit. If it fails, start a new pause.

Here is a single-worker version. Give it a clock reading so we can test a minute of waiting in a fraction of a second.

```python
# try_breaker.py
class CoolingDown(Exception):
    pass


class Breaker:
    def __init__(self, threshold=2, pause=60):
        self.threshold = threshold
        self.pause = pause
        self.failures = 0
        self.retry_at = None

    def call(self, now, read):
        if self.retry_at is not None and now < self.retry_at:
            raise CoolingDown(f"wait until {self.retry_at}")
        try:
            value = read()
        except ConnectionError:
            self.failures += 1
            if self.failures >= self.threshold:
                self.retry_at = now + self.pause
            raise
        self.failures = 0
        self.retry_at = None
        return value


def unavailable():
    raise ConnectionError("offline")


breaker = Breaker()
for second, read in [(0, unavailable), (2, unavailable), (5, unavailable),
                     (61, unavailable), (62, lambda: "back"), (63, lambda: "ok")]:
    try:
        print(second, breaker.call(second, read))
    except (ConnectionError, CoolingDown) as error:
        print(second, error)
```

Before you run `python try_breaker.py`, count the actual calls. The answer is four.

```text
0 offline
2 offline
5 wait until 62
61 wait until 62
62 back
63 ok
```

At second 2 the second failure sets a deadline of 62. Seconds 5 and 61 never reach the service. Second 62 is the trial. Replace its function with `unavailable`. The next call at 63 now says `wait until 122`.

In real code use a clock that measures elapsed time reliably. Decide whether the breaker counts individual attempts or exhausted retry sequences. Wrapping `Patient` with the breaker counts an entire failed sequence as one failure. Putting the breaker inside `Patient` counts each network failure. With several workers, coordinate updates and allow just one trial after the pause. Otherwise all the blocked workers may test the service at once.

## Keep useful results without pretending the job finished

Suppose the finder succeeds and the ranking service fails. We already have numbered complaints. Sort them by file and line, label the report “unranked”, and keep the ranking step pending. This is **graceful degradation**. We delivered the part whose evidence survived.

If the checker is unavailable, mark findings unconfirmed. If the permission check is unavailable, stop the protected action. A fallback must preserve the original permissions and contract. A second model may have a different data policy or handle tool calls differently. Test that path before relying on it.

An older response is useful only if its inputs, source version, permissions and age still fit. Never quietly substitute yesterday's stock count for today's order. Record whether a result was fresh, reused or produced by a fallback.

## Catch a loop that never crashes

Write the last three requests as pairs of tool name and normalized arguments. Add the result or a short identifier for it. Three identical reads with the same error and no new information are evidence of a stuck loop. Two reads separated by an actual file change can be useful. Polling a long job is different again. Give it a schedule, a deadline and a status to watch for.

**Try it.** A review asks for three different missing files, then repeats the whole sequence. Would a check for three consecutive identical calls catch it?

<details>
<summary>Reason it through</summary>

No. Look for repeated sequences or a lack of progress, such as no new files checked in six rounds. Start with a hard round limit as a backstop. Record the last useful observation and stop with a clear reason. Chapter 16 shows what that record should contain.

</details>

---

[← Chapter 14: The night shift](14-the-night-shift.md) · [Study guide](README.md) · [Chapter 16: Follow a run and its cost →](16-traces-and-cost.md)
