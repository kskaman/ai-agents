# Chapter 1: Why a clever model is not enough

*Book chapter 3 · PDF pages 27–38*

Calculate how often a multi-step job succeeds when a check misses errors.

**Practice**  `python reliability.py` → `python retry.py` → `python try_checks.py` · [Get the files](README.md#practice-files)

Here is the simplest agent anyone could think of. Write a note that says, "You are an autonomous agent. You can search the web, read pages and write files. Complete this task." Push it through the slot and wait.

Sometimes it works beautifully, which is why it fools people. To see what goes wrong, we need to think about what the person in the room can actually do.

## A report about files nobody opened

Suppose you ask, "Read my project and list its security problems."

The person in the room has never seen your project. They have no way to open it. They have, however, read thousands of security reports, and they know exactly what one looks like. So out comes a neat report with headings, severity levels and sensible advice. It may even name a file you don't have.

Nobody lied to you. You asked for something shaped like a security report, and you got one.

**A wrong answer can look just as good as a right one.** Ordinary software can also fail quietly. A language model adds a particular challenge because it can supply a convincing explanation for a result it never obtained. Reading the prose carefully won't tell you which files it actually opened. You have to check against something outside the text, such as the file itself.

## Why long tasks go wrong

You might reply that models are good and usually right. Let's do the arithmetic.

Suppose each step of a task goes right 95 times out of 100. Suppose also that one step's mistakes don't depend on another's, and that nothing catches a mistake once it is made. The whole task succeeds only if every step does, so we multiply:

```python
# reliability.py
for steps in [1, 5, 10, 20]:
    print(f"{steps:>2} step{'s' if steps != 1 else ''}: {0.95 ** steps:.0%} chance that every step is right")
```

```text
 1 step: 95% chance that every step is right
 5 steps: 77% chance that every step is right
10 steps: 60% chance that every step is right
20 steps: 36% chance that every step is right
```

The 95% is a number I made up for the example, and real mistakes do affect each other. In this example a twenty-step task fails more often than it works. You can't infer that rate from the length alone. If all twenty steps depend on one stock list and the only possible fault is a stale list, the entire job might succeed 95% of the time. Repeating a lookup against that same list won't make it fresher.

Now change one thing. After each step, a check catches a bad result and the step gets one more try. A step fails only if it goes wrong twice in a row:

```python
# retry.py
retry = 1 - 0.05 ** 2
print(f"One step, with a check and one retry: {retry:.2%}")
print(f"20 steps, with a check and one retry: {retry ** 20:.0%}")
```

```text
One step, with a check and one retry: 99.75%
20 steps, with a check and one retry: 95%
```

We went from 36% to 95% with the same model. All we added was a check and a second chance. This assumes the check catches every mistake, which no real check does, but you can see why so much of this guide is about checking.

### What if the check misses half the mistakes?

Imagine 10,000 first attempts. About 9,500 are right. Of the 500 wrong answers, a check that spots half sends 250 back. The other 250 slip through. Of those sent back, about 238 succeed on a fresh attempt. We assume the check never rejects a correct answer, and a retry has the same independent chance of success.

```python
# try_checks.py
for caught in (0, 0.5, 1):
    right = 0.95 + 0.05 * caught * 0.95
    print(f"caught {caught:.0%} | all 20 right {right ** 20:.1%}")
```

The middle run lands near 59%. Read the multiplication as “first try failed **and** we noticed **and** the next try worked.” If a retry simply repeats the same error, replace the last 0.95 with zero. The extra call buys nothing. Before adding retries, ask what will change on the next attempt and whether repeating the action is safe.

## Six ways a bare agent fails

| What you see | What happened |
| --- | --- |
| Three runs give three different answers | Nothing holds the output to a fixed form or method |
| A small early mistake ruins the ending | Later steps trusted an earlier one, and nobody checked |
| It searches the web for a file on your disk | It had tools that didn't suit the job, and chose one |
| It forgets what it read at the start | The conversation filled up with material it no longer needed |
| It tries the same broken thing again and again | Nothing told it to stop |
| It reports success on work it never did | Nobody compared its claim with a record of what ran |

Look down the right-hand column. In every row, something was missing *outside* the room. A better-read person inside would make some of these rarer, but wouldn't add the missing check, limit or record.

### Build a failure log

Take a bad run and find the **first place** where something required was missing. A failure log is most useful when it points to one change you can test.

| First symptom | Try this change | Reproduce it in |
| --- | --- | --- |
| Answer format varies | Require a form with named fields | Chapter 4 |
| A wrong intermediate result survives | Validate each handoff | Chapter 6 |
| An irrelevant tool runs | Give this job a smaller menu | Chapter 5 |
| Yesterday's decision is lost | Retrieve a dated decision record | Chapter 8 |
| The same request repeats | Limit rounds and detect lack of progress | Chapters 3 and 15 |
| The report claims work that never ran | Check the underlying record | Chapters 9 and 23 |

If you already use a chat assistant, try the three jobs below with harmless sample data. Record what it actually saw, any tool calls the interface shows, and the first unsupported claim. If no tool history is visible, mark it “unknown”. You can do the same investigation with the supplied records alone.

## A better way to think about it

People often picture an agent as a junior employee: give them a goal and come back later. An employee, though, knows that a blank web page doesn't mean the product is free. They notice when today's answer contradicts yesterday's. We can't count on a model for that.

Think of a power saw instead. It cuts far better than you can by hand, and it has no idea where the cut should go. So we build a bench, a fence and a guard around it. Nobody thinks less of the saw for needing a guard.

The next chapter draws the plan for the bench, and in Chapter 3 we start building it.

## Investigate a convincing answer

Here are three jobs for the same bakery assistant. Decide which answers you can release before opening the explanation.

| Request | What the program recorded | Draft answer |
| --- | --- | --- |
| Double a batch of 12 | Calculator returned 24 for `2 * 12` | “24 muffins.” |
| Compare prices at two shops | A returned $4 per loaf. B timed out. | “A is cheaper.” |
| Check the recipe on disk | Search returned a public recipe. No local read ran. | “Your recipe uses eggs.” |

<details>
<summary>Compare your decisions</summary>

Release the first. For the second, report A's price and the missing comparison. A timeout gives no information about B's price. For the third, stop and ask for the file or a permitted way to read it. A successful tool call can still provide the wrong evidence for the question.

Now change B's reply to “$6 for two loaves.” A comparison needs one more check, the unit. B costs $3 per loaf. Keep this case in your log. When we reach Chapter 13 it can become a test that catches a plausible but wrong answer.

</details>

## Check yourself

1. Why is it hard to spot a model's mistake by reading its answer?
2. In the arithmetic above, which assumption is least realistic?
3. An agent says it ran your tests and they passed. What would you want to see?

<details>
<summary>Answers</summary>

1. The model produces fluent, well-organised text whether or not the content is right. The mistake only shows up when you compare the answer with something outside it.
2. You could argue for either one. Real mistakes aren't independent, and no check catches everything.
3. A record made by the program that ran the tests: the command, its output and its exit code. The agent's sentence about the tests is only a claim.

</details>

---

[← Before you start](00-before-you-start.md) · [Study guide](README.md) · [Chapter 2: The shell and the core →](02-the-shell-and-the-core.md)
