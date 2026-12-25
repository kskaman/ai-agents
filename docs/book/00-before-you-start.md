# Before you start

By the end of this guide you will have written a working AI agent: a program that takes a question, decides what it needs to find out, uses tools to find it, and gives an answer your code can rely on. You will also understand every line of it.

If you know what a Python function, a loop and a dictionary are, you're ready. We'll take the new ideas one at a time, and build something with each.

## The person in the locked room

One picture will carry us all the way through.

Imagine a very well-read person sitting in a locked room. The door has a slot. You push a note in, and a note comes back. This person can discuss almost anything, but they have no window, no phone and no computer. They can't look up today's weather. They can't open a file on your desk. When you push in a new note, they don't even remember the last one, so you have to send the whole conversation again each time.

That is a language model. Text goes in, and text comes out.

You are standing outside the door. You can read files, make phone calls and check facts. Suppose the note that comes back says, "Please look up the weather in Tokyo." You look it up, write "71°F, clear" on a new note and push it through the slot. Now the person can give a useful answer.

**An agent is the two of you working together.** The person in the room chooses what to ask for. The program outside does the work and decides what is allowed.

No picture is perfect. A real model isn't a person, and it doesn't want or intend anything. The picture is good for one purpose: remembering what the model can and can't reach.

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
| 14 | Can I leave it alone at night? | `night.py`, a shift that always leaves a note |

## Set up

You need Python 3.12 or newer. Make an empty folder, open a terminal in it and install one package:

```bash
pip install pydantic
```

Until the end of Chapter 5 you don't need an API key, and nothing costs money. We'll practise with a **pretend model**, whose replies we write in advance. You will see every moving part, and get the same output every time. When the machinery works, swapping in a real model takes one small file.

When a code block starts with a file name, such as `# agent.py`, save it under that name. Type the code yourself if you can bear to. You will make mistakes, and fixing them teaches more than reading does. Blocks that start with `# From` are excerpts from a larger project, for reading only.

## Two habits

1. **Plan before you edit.** A wrong plan costs a message to fix. Wrong code costs a review and a rewrite.
2. **Check before you believe.** An agent saying "done" is a claim. A passing test is evidence.

You'll spend much of the next fourteen chapters teaching a program the second habit.

## Where this comes from

The path through the ideas was inspired by *Building Agentic Systems* by Yuri Syuganov, which is worth reading for its stories from real systems. The explanations and programs here are our own. The full-size examples come from Task Operator, the project this guide lives in.
