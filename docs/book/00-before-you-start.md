# Before you start

*Book chapters 1, 2 · PDF pages 9–12, 13–24*

Learn how a model and a program exchange information.

By the end of this guide you will have written a working AI agent: a program that takes a question, chooses tools, looks at their results and proposes an answer. You'll learn which parts your code can verify and where you still need a human. You will also understand every line of it.

If you know what a Python function, a loop and a dictionary are, you're ready. We'll take the new ideas one at a time, and build something with each.

## The person in the locked room

One picture will carry us all the way through.

Imagine a very well-read person sitting in a locked room. The door has a slot. You push a note in, and a note comes back. This person can discuss almost anything, but they have no window, no phone and no computer. They can't look up today's weather. They can't open a file on your desk. When you push in a new note, they don't even remember the last one, so you have to send the whole conversation again each time.

That is a language model. Text goes in, and text comes out.

You are standing outside the door. You can read files, make phone calls and check facts. Suppose the note that comes back says, "Please look up the weather in Tokyo." You look it up, write "71°F, clear" on a new note and push it through the slot. Now the person can give a useful answer.

**An agent is the two of you working together.** The person in the room chooses what to ask for. The program outside does the work and decides what is allowed.

No picture is perfect. A real model isn't a person, and it doesn't want or intend anything. The picture is good for one purpose: remembering what the model can and can't reach.

### Five words for what goes through the slot

* A **large language model** or **LLM** generates a continuation from the information it is given. That can be a sentence or a structured request for a tool.
* A **prompt** gives it a task or instructions. A **system prompt** describes its job and ground rules. A user message contains the particular question.
* **Context** is everything available to the model for this call, including earlier messages you send again, tool descriptions and results. The **context window** limits how much fits.
* A **token** is a small chunk of text. A long word may take several tokens. A model service may charge different amounts for reading input and generating output.
* An **API** is an interface one program uses to ask another for work. The provider's Python package translates our function call into a network request. The **API key** identifies the account that authorizes the call. The pretend model runs entirely in Python.

## Try one turn on paper

Draw two columns, **model** and **program**. Someone asks how many muffins are left. The model writes `count_stock("muffin")`. Can you fill in the answer yet?

Cover the model column. In the program column put a tiny stock list, `{"muffin": 6}`. Look up the item and pass back `6`. Now the model can say “There are six muffins.” Change the item to “scone” and repeat. A missing entry means **unknown** unless the shop has explicitly decided it means zero. A good agent preserves that difference all the way to its answer.

That little exchange has four parts. The **goal** is what the user wants. The **action** is a request to use a tool. The **observation** is what the program reports back. The **answer** is a claim you can compare with that observation. In a chat app the software may handle tools and conversation history for you. Here we build that software ourselves.

## What you will build

| Chapter | The question | What you make |
| --- | --- | --- |
| 1 | Why can't we ask the person in the room to do everything? | A short calculation that settles it |
| 2 | Who should be in charge of what? | A shell that can say no |
| 3 | How do the notes go back and forth? | `agent.py`, a working loop |
| 4 | How do we get answers a program can use? | `contracts.py`, a form for the answer |
| 5 | How do we let the model do things safely? | `tools.py`, then a real model |
| 6 | What if the job is too big for one conversation? | `pipeline.py`, several agents in a row |
| 7 | What if the program stops halfway? | `jobs.py`, a pipeline that carries on |
| 8 | What should it remember next time? | `memory.py`, a box of cards |
| 9 | Do the parts work together on real code? | `reviewer.py`, a complete agent |
| 10 | Would a second agent catch the mistakes? | `second_reader.py`, and a way to keep score |
| 11 | Can several agents work at once? | `many_hands.py`, a foreman made of code |
| 12 | When must it stop and ask? | `changes.py`, repairs that wait for your yes |
| 13 | How do I test something that varies? | `test_shell.py`, recordings and an exam |
| 14 | How will I know whether it ran last night? | `night.py` and an independent morning check |
| 15 | When should it stop retrying? | A circuit breaker with a pretend clock |
| 16 | Why did Monday cost twice as much? | A trace and a cost calculation |
| 17 | Can two shops use it without mixing their data? | A permission test with two sessions |
| 18 | Can a job take several days? | A five-item job you can interrupt |
| 19 | How can it find its way around code? | A Python source map |
| 20 | How do I turn a request into a checked project? | A ticket scheduler and a validation loop |
| 21 | How can teammates run it? | A command with a preview |
| 22 | How would I choose a framework? | A comparison through an adapter |
| 23 | What if the model changes? | A price comparison with five evidence checks |

## Set up

You need Python 3.12 or newer. Use a separate practice folder so examples that create files stay away from your project. In PowerShell, starting in a directory where you want the folder to live, run

```powershell
mkdir agent-practice
cd agent-practice
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "pydantic>=2,<3"
python -c "import sys, pydantic; print(sys.version, pydantic.__version__)"
```

Look for Python 3.12 or later and Pydantic 2.x. Pydantic checks whether data fits the forms we design in Chapter 4. If activation is unavailable, use `.\.venv\Scripts\python.exe` in place of `python` for installation and every run. On macOS or Linux use `python3` to create the environment and `source .venv/bin/activate` to activate it.

Save plain text files in UTF-8. Run them from the practice folder with a command like `python try_loop.py`. When a chapter supplies a complete replacement for a file, keep a copy of the old version in a different folder. An earlier exercise can depend on that version.

You can follow the practice route without paying for model calls. Chapter 5 introduces a separate, optional live route that can incur charges. We'll practise with a **pretend model**, whose replies we write in advance. You will see every moving part, and get the same output every time. When the machinery works, swapping in a real model takes one small file.

When a code block starts with a file name, such as `# agent.py`, save it under that name. Type the code yourself if you can bear to. You will make mistakes, and fixing them teaches more than reading does. Blocks that start with `# From` are excerpts from a larger project, for reading only.

### A shortcut for the practice files

You can also have [practice.py](practice.py) copy the named examples from the notes. It takes a **guide** chapter number and a new folder name. If you created `agent-practice` inside the repository, run `cd ..` once to return to the repository root. Keep your Python environment active. From the repository root, try

```powershell
python docs/book/practice.py 3 practice-03
cd practice-03
python try_loop.py
```

The last line of the run should say `Messages sent each round: [1, 3, 5]`. Go back to the repository root with `cd ..` before copying the next chapter. Choose a different folder each time. This keeps older versions of `agent.py` working and protects your experiments. The helper copies complete named listings. Short snippets inside exercises are for you to try or add yourself.

## Two habits

1. **Plan before you edit.** A wrong plan costs a message to fix. Wrong code costs a review and a rewrite.
2. **Check before you believe.** An agent saying "done" is a claim. A passing test is evidence.

You'll practise the second habit every time you compare an answer with the result of a tool.

## Keep a learning log

The book offers two ways in. You can direct a coding assistant and inspect its work, or write the program yourself. These notes take the second path. If you use an assistant too, give it one small job, ask for a plan, predict the result yourself, then compare the actual run with both predictions.

Try this first entry in `lab.md`.

| Before running | After running |
| --- | --- |
| I expect a missing scone to give “unknown”. | Record the actual reply and the lookup result. |
| A zero would be misleading. | Save the failing case as a test if you see one. |

When the same instruction keeps coming up, decide where it belongs. “Use grams” is a project convention. “Check stock, then check reservations” is a reusable procedure. “Only the manager may edit stock” needs a permission check in code. “Review the missing scone case tomorrow” belongs on a task list that survives a closed chat. This is the practical idea behind the book's quick start.

[Find the matching book chapter and practice run](README.md)

### If you use a coding assistant alongside Python

The book's quick start uses Claude Code to illustrate these ideas. Read a session as a sequence of decisions. What information did the assistant receive? What did it choose? Which rule allowed the action? Where is the evidence that the work finished?

| Need | Where it belongs in the book's example | Our equivalent |
| --- | --- | --- |
| A short project overview and common commands | `CLAUDE.md` | The introduction and setup instructions |
| Conventions that matter only to a particular folder | Scoped rules | Give a worker only the relevant instructions |
| A clearly limited second reader | A specialized agent | The checker in Chapter 10 |
| A repeatable procedure | A skill | The checklist in Chapter 21 |
| An automatic check after a known event | A hook that starts a check | Run a test after making an edit |
| A limit that must always hold | Enforced permissions | Refuse a request before execution |
| Unfinished work | A backlog on disk | The job folder and learning log |

Start with a single conversation. When the subject changes, carry forward the agreed facts and open tasks. Give a second worker a separate workspace if both may edit files. For a job with nobody watching, plan for missing inputs and missed runs before using a scheduler. These choices make sense with or without the book's particular tools.

## Where this comes from

The path through the ideas was inspired by *Building Agentic Systems* by Yuri Syuganov, which is worth reading for its stories from real systems. The explanations and programs here are our own. The full-size examples come from Task Operator, the project this guide lives in.

---

[Study guide](README.md) · [Chapter 1: Why a clever model is not enough →](01-why-a-clever-model-is-not-enough.md)
