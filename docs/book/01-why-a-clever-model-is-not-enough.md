# Chapter 1: Why a clever model is not enough

Here is the simplest agent anyone could think of. Write a note that says, "You are an autonomous agent. You can search the web, read pages and write files. Complete this task." Push it through the slot and wait.

Sometimes it works beautifully, which is why it fools people. To see what goes wrong, we need to think about what the person in the room can actually do.

## A report about files nobody opened

Suppose you ask, "Read my project and list its security problems."

The person in the room has never seen your project. They have no way to open it. They have, however, read thousands of security reports, and they know exactly what one looks like. So out comes a neat report with headings, severity levels and sensible advice. It may even name a file you don't have.

Nobody lied to you. You asked for something shaped like a security report, and you got one.

This is the most important fact about language models for an engineer: **a wrong answer looks just as good as a right one.** An ordinary program that fails usually crashes or prints nonsense. A model that fails can hand you a clean, confident page. You can't tell the two apart by reading more carefully. You have to check against something outside the text, such as the file itself.

## Why long tasks go wrong

You might reply that models are good and usually right. Let's do the arithmetic.

Suppose each step of a task goes right 95 times out of 100. Suppose also that one step's mistakes don't depend on another's, and that nothing catches a mistake once it is made. The whole task succeeds only if every step does, so we multiply:

```python
for steps in [1, 5, 10, 20]:
    print(f"{steps:>2} steps: {0.95 ** steps:.0%} chance that every step is right")
```

```text
 1 steps: 95% chance that every step is right
 5 steps: 77% chance that every step is right
10 steps: 60% chance that every step is right
20 steps: 36% chance that every step is right
```

The 95% is a number I made up for the example, and real mistakes do affect each other. The shape of the result still holds. Small errors multiply, and a twenty-step task fails more often than it works.

Now change one thing. After each step, a check catches a bad result and the step gets one more try. A step fails only if it goes wrong twice in a row:

```python
retry = 1 - 0.05 ** 2
print(f"One step, with a check and one retry: {retry:.2%}")
print(f"20 steps, with a check and one retry: {retry ** 20:.0%}")
```

```text
One step, with a check and one retry: 99.75%
20 steps, with a check and one retry: 95%
```

We went from 36% to 95% with the same model. All we added was a check and a second chance. This assumes the check catches every mistake, which no real check does, but you can see why so much of this guide is about checking.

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

## A better way to think about it

People often picture an agent as a junior employee: give them a goal and come back later. An employee, though, knows that a blank web page doesn't mean the product is free. They notice when today's answer contradicts yesterday's. We can't count on a model for that.

Think of a power saw instead. It cuts far better than you can by hand, and it has no idea where the cut should go. So we build a bench, a fence and a guard around it. Nobody thinks less of the saw for needing a guard.

The next chapter draws the plan for the bench, and in Chapter 3 we start building it.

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
