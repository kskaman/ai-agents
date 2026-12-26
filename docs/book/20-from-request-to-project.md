# Chapter 20: From a request to a checked project

*Book chapter 23 · PDF pages 361–384*

Turn a business rule into acceptance tests.

**Practice**  `python try_operator.py` · [Get the files](README.md#practice-files)

The bakery owner says, “Stop impossible discounts. Keep the till working.” You could send that sentence straight to a coding model. First decide what a passing result looks like. Should an excessive discount be rejected, capped or carried forward? What does a negative one mean?

An **operator** is the program that coordinates the work. A planner can propose tasks and a worker can draft changes. The operator chooses which phase runs, checks what it produced, saves it and stops where a human decision is required.

## Make the request testable

Suppose the owner chooses two rules. A discount bigger than the basket is capped at the basket total. A negative discount is refused. For this exercise inputs are integers in pence, basket totals are nonnegative and “refused” means raising `ValueError`. A shop with another policy needs another set of tests.

| Phase | What comes in | What should come out | Reason to pause |
| --- | --- | --- | --- |
| Understand | Owner's request and repo map | Requirements, constraints, open questions | A business decision is missing |
| Plan | Agreed requirements | Work packages and dependencies | A person must approve scope |
| Decompose | Approved package | Small tickets with file targets and acceptance checks | Two tickets claim the same change |
| Execute | A ready ticket and its context | Proposed patch and test evidence | A write needs approval |
| Validate | Combined result and original requirements | Passes, failures, gaps and disposition | Any required check failed or never ran |

A **work package** describes an outcome such as consistent discount handling. A **ticket** should be small enough to review in one sitting. “Update discounts” is vague. “In orders.py, refuse negative discounts and add a test for −1” gives a worker a target and a stopping point.

## Build a miniature operator

We'll use two prewritten implementations in place of generated patches. That lets us test the coordinator without executing model-generated code. This lab runs in memory. The earlier checkpoint and approval chapters show how to persist each transition.

```python
# try_operator.py
from graphlib import TopologicalSorter
from pydantic import BaseModel, Field


class Ticket(BaseModel):
    key: str = Field(min_length=1)
    needs: list[str] = Field(default_factory=list)
    acceptance: str = Field(min_length=1)


def schedule(tickets):
    graph = {item.key: set(item.needs) for item in tickets}
    if len(graph) != len(tickets):
        raise ValueError("Duplicate ticket")
    for key, needs in graph.items():
        missing = needs - graph.keys()
        if missing:
            raise ValueError(f"{key} needs unknown tickets {sorted(missing)}")
    return list(TopologicalSorter(graph).static_order())


def draft(basket, discount):
    return basket - min(discount, basket)


def revised(basket, discount):
    if discount < 0:
        raise ValueError("Negative discount")
    return draft(basket, discount)


def validate(candidate):
    failures = []
    for discount, expected in [(0, 10), (3, 7), (10, 0), (15, 0), (-1, "refused")]:
        try:
            actual = candidate(10, discount)
        except ValueError:
            actual = "refused"
        if actual != expected:
            failures.append((discount, expected, actual))
    return failures


plan = [
    Ticket(key="rule", acceptance="Agree on negative and excessive discounts"),
    Ticket(key="total", needs=["rule"], acceptance="Apply both rules in orders.py"),
    Ticket(key="till", needs=["total"], acceptance="Check the caller with both rules"),
]
print(schedule(plan))
for attempt, candidate in enumerate([draft, revised], 1):
    failures = validate(candidate)
    print("Attempt", attempt, failures)
    if not failures:
        print("Ready for integration review")
        break
else:
    print("Stop and ask for help")
```

Run `python try_operator.py`.

```text
['rule', 'total', 'till']
Attempt 1 [(-1, 'refused', 11)]
Attempt 2 []
Ready for integration review
```

The first candidate followed the cap rule perfectly. With a discount of −1 it charged 11 on a basket of 10. A vague report like “validation failed” gives a worker little help. The tuple gives the failing input, expected outcome and actual outcome. In a live repair loop return that small record, keep the old tests and set a repair limit. If both candidates fail, the loop stops.

## Break the plan and the solution separately

1. Change `needs=["total"]` to `needs=["totals"]`. Expect an unknown-ticket error. The explicit check matters because the graph library can treat an unlisted prerequisite as a new node.
2. Put `needs=["till"]` on the rule ticket. Now every ticket is known, but the schedule contains a cycle. No starting point exists.
3. Restore the plan. Remove the negative test from `validate`. The first candidate now passes. Did the code improve? Restore the test before continuing.

A valid dependency order says work **could** proceed in that order. It doesn't prove the tickets were implemented. Our miniature program schedules a plan and checks candidate arithmetic. It doesn't edit `orders.py`, run checkout or verify the till ticket. An operator that announced “project complete” here would repeat Chapter 1's mistake.

## Connect this to the agent you built

For each ticket create a `Step` with a narrow input, a small toolbox and a checked output. The planner gets the map and requirements. The worker gets the ticket, permitted files and relevant prior results. The reviewer gets the proposal and original acceptance examples. Keep the source of truth in the job folder. A conversation can be rebuilt from it.

Save the approved version of the plan. If someone changes the policy from cap to reject, invalidate the dependent tickets, tests and approvals. Preserve unrelated work. Keep a report that links each requirement to a test result and identifies everything still unverified.

**Final exercise.** Add a zero-basket case and a test for a normal purchase with no discount. Then write a one-line status for the owner. A truthful example is “Both discount rules passed the sample arithmetic checks. Checkout integration still needs testing.” That tells the next person exactly where to pick up.

---

[← Chapter 19: Give the agent a map of the code](19-a-map-of-the-code.md) · [Study guide](README.md) · [Chapter 21: A tool your team can use →](21-a-tool-your-team-can-use.md)
