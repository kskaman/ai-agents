# Learning AI agents by building one

Start with [Before you start](00-before-you-start.md). You'll play both sides of a tool call on paper, then build a Python agent that can inspect a small bakery project, explain a finding, stop for approval and pick up after a failure.

These notes follow Yuri Syuganov's *Building Agentic Systems*. The guide keeps its own numbering so the original Python examples and diagrams still fit together. The table below follows the book's order. The page numbers count from the first page of the supplied PDF, including its front matter.

## Practice files

You need Python 3.12 or later and Pydantic 2. See [setup instructions](00-before-you-start.md#set-up) for a virtual environment. The main exercises use local data and pretend models. The live sections in Chapters 5, 9 and 14 are optional, send data to a provider and can cost money. You can finish the course offline after installing Pydantic.

**Start in the repository root** with your practice environment active. For example, to try the loop in guide Chapter 3, run

```powershell
python docs/book/practice.py 3 practice-03
cd practice-03
python try_loop.py
python try_stuck.py
cd ..
```

Look for `[1, 3, 5]` in the first run and a stop after two rounds in the second. The first number counts messages sent to the model. The second experiment limits how often it may reply.

[practice.py](practice.py) copies the named Python listings through the **guide chapter number** you choose. It creates a new folder, checks syntax and runs none of the examples. Chapters 3, 4 and 5 each have a different version of `agent.py`. The helper selects the right one and leaves out obsolete demos. Short snippets and suggested edits are for you to try by hand.

1. Use a new destination for each lesson, such as `python docs/book/practice.py 9 practice-09`. You can keep practice folders outside this repository by giving a full destination path.
2. Open the lesson. **Practice** at the top lists the local commands in order. Run them inside that lesson's folder. The arrows show sequence. Enter one command at a time.
3. Keep the same folder within a lesson. The bakery and restart examples rely on files made by earlier runs. Several examples reset sample data or create reports. Use a disposable folder and sample files only.
4. Predict the result, run it, then change one input. Write down the first observation that explains the difference. Check the worked answers after you've made your own prediction.

If a scripted model runs out of replies, check the run order and whether old checkpoints skipped a step. For a clean start, copy the chapter into another new directory. If Python can't find `pydantic`, check the interpreter with `python -c "import sys, pydantic; print(sys.executable, pydantic.__version__)"`. Use that same interpreter for installation and practice.

## Reading paths

| Goal | Guide chapters | What to show when finished |
| --- | --- | --- |
| Understand the basic loop | 0–5 | One working call, one refusal and one corrected answer |
| Build a reviewer | 6–9 | A report with evidence that survives a restart |
| Work with multiple agents and people | 10–12 | A rejected finding, a parallel run and a refused edit |
| Test and operate the system | 13–18 | A repeatable test, trace, budget and resumable job |
| Apply it to a project | 19–23 | A source map, a testable plan, a team command and a final comparison |

## Book chapters and matching notes

| Book chapter | PDF pages | Guide lesson |
| --- | --- | --- |
| 1. Introduction: How to Use This Book | 9–12 | [Before you start](00-before-you-start.md) |
| 2. Quick Start: From Zero to Orchestration | 13–24 | [Before you start](00-before-you-start.md) |
| 3. The Myth of Autonomous Agents | 27–38 | [1: Why a clever model is not enough](01-why-a-clever-model-is-not-enough.md) |
| 4. What We Are Actually Building | 39–58 | [2: The shell and the core](02-the-shell-and-the-core.md) |
| 5. The Agent Loop: Reason, Act, Observe | 59–76 | [3: The agent loop](03-the-agent-loop.md) |
| 6. Structured Outputs and Contracts | 79–96 | [4: Answers a program can use](04-contracts.md) |
| 7. Tools and Function Calling | 97–116 | [5: Tools, and how to hand them over safely](05-tools.md) |
| 8. Designing the Execution Model | 117–132 | [6: Jobs too big for one conversation](06-bigger-jobs.md) |
| 9. State Management | 133–148 | [7: Picking up where you left off](07-picking-up-where-you-left-off.md) |
| 10. Memory That Works | 149–164 | [8: What to remember](08-what-to-remember.md) |
| 11. Your First Agent, End to End | 165–178 | [9: One complete agent](09-one-complete-agent.md) |
| 12. From One Agent to Many: Roles and Specialization | 183–196 | [10: A second reader](10-a-second-reader.md) |
| 13. Orchestration Patterns | 197–212 | [11: Many hands](11-many-hands.md) |
| 14. Parallel Execution and Conflict Resolution | 213–228 | [11: Many hands](11-many-hands.md) |
| 15. Human-in-the-Loop Design | 229–244 | [12: Asking first](12-asking-first.md) |
| 16. Reliability Engineering for Agents | 249–264 | [14: The night shift](14-the-night-shift.md), [15: When to stop retrying](15-when-to-stop-retrying.md) |
| 17. Observability and Debugging | 265–278 | [14: The night shift](14-the-night-shift.md), [16: Follow a run and its cost](16-traces-and-cost.md) |
| 18. Cost Engineering | 279–296 | [14: The night shift](14-the-night-shift.md), [16: Follow a run and its cost](16-traces-and-cost.md) |
| 19. Evaluation and Testing | 297–310 | [13: Testing something that varies](13-testing-something-that-varies.md) |
| 20. Security and Governance | 311–326 | [17: Who can do what?](17-who-can-do-what.md) |
| 21. Long-Running and Resumable Workflows | 331–346 | [14: The night shift](14-the-night-shift.md), [18: A job that takes days](18-a-job-that-takes-days.md) |
| 22. Repo-Aware Agents | 347–360 | [19: Give the agent a map of the code](19-a-map-of-the-code.md) |
| 23. The AI Project Operator | 361–384 | [20: From a request to a checked project](20-from-request-to-project.md) |
| 24. Designing Agent Systems for Teams | 385–402 | [21: A tool your team can use](21-a-tool-your-team-can-use.md) |
| 25. Frameworks: What They Do and When to Use Them | 407–422 | [22: Choosing a framework](22-choosing-a-framework.md) |
| 26. The Evolving Landscape | 423–434 | [23: What changes with the next model?](23-the-next-model.md) |

Chapter 14 of the guide brings reliability, traces, cost and recovery together in one simulated week. Chapters 15–18 take those topics apart so you can test them separately. Guide Chapter 13 teaches evaluation before the night shift, so you can check the program before leaving it unattended.

## When a run surprises you

| Symptom | First question | Lesson |
| --- | --- | --- |
| The answer sounds right but the facts changed | Which observation actually reached the model? | [The loop](03-the-agent-loop.md) |
| The result looks valid but is wrong | What does the contract prove? | [Answer forms](04-contracts.md) |
| Yesterday's answer comes back | Which inputs were included in the fingerprint? | [Saved work](07-picking-up-where-you-left-off.md) |
| An edit looks fine but its meaning changed | Did the whole file match the approved preview? | [Approval](12-asking-first.md) |
| A better score disappears tomorrow | Did you measure ordinary variation? | [Testing](13-testing-something-that-varies.md) |
| The run got expensive | Which step repeated, and why? | [Trace and cost](16-traces-and-cost.md) |
| A model upgrade looks impressive | Does it pass the same difficult cases? | [Final lab](23-the-next-model.md) |

The teaching programs live in these Markdown files. Sections about [Task Operator](../../task_operator/) point to the separate application in this repository. Its features and function signatures differ from the practice programs.
