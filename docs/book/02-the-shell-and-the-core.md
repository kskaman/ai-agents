# Chapter 2: The shell and the core

Let's look at who does what when an agent answers a question.

You ask, "What's the weather in Tokyo, in Celsius?" The program sends your question to the model. The model writes back, "Look up the weather in Tokyo." The program does it. The model writes, "Now work out (71 − 32) × 5 / 9." The program does that too. Then the model writes the answer.

Go through that again and count how many things the model *did*. It wrote three notes. The program did everything else.

## A deterministic shell around a probabilistic core

The two sides need names. These come from Yuri Syuganov's *Building Agentic Systems*, and we'll use them from here on.

The **probabilistic core** is the model. "Probabilistic" means that if you ask twice, you may get two different replies. It is good at things we don't know how to write rules for: understanding a loosely worded question, or judging which of two paragraphs matters.

The **deterministic shell** is ordinary code. "Deterministic" means the same input gives the same behaviour. It is good at rules: counting, checking, remembering and refusing.

![The user's question passes through the shell to the model. The model's request comes back to the shell, which checks it before running a tool.](images/ch02-shell-and-core.svg)

Notice in the drawing that no arrow runs from the model to a tool. Every request passes through the check first. The model can write "delete everything" on a note, and it remains a note until our code acts on it.

## Dividing the work

When you aren't sure which side a job belongs to, ask: **could I write down an exact rule for this?** If you could, give it to the shell. If you couldn't, it may be a job for the model.

| Job | Exact rule? | Who does it |
| --- | --- | --- |
| Work out what the user is asking | No | Model |
| Stop after 10 rounds | Yes | Shell |
| Choose which tool might help | No | Model |
| Check that the tool is allowed | Yes | Shell |
| Add up two numbers | Yes | Shell, through a calculator tool |
| Decide whether a paragraph is relevant | No | Model |
| Remember which tools ran | Yes | Shell |

Adding numbers surprises people. A model can often do it, but a calculator always can, and it's nearly free. Save the model for work that needs it.

## A tiny shell

Here is the idea in a few lines. The pretend model suggests an action, and the shell decides.

```python
ALLOWED = {"read_file", "calculate"}

def shell(request):
    if request not in ALLOWED:
        return f"Refused: {request} is not on the list."
    return f"Running {request}."

for request in ["read_file", "delete_file"]:
    print(shell(request))
```

```text
Running read_file.
Refused: delete_file is not on the list.
```

You could add "please never delete files" to the model's instructions, and it would probably listen. This version doesn't depend on "probably". There is no wording, however clever, that gets `delete_file` past that `if`.

## How much freedom to give

You choose how many decisions the model makes. Think of a dial.

At the low end is a **chain**. Your code runs fixed steps, and the model fills in the content: summarise this, then translate it. You can predict every step in advance.

At the high end is an **agent loop**. After each result the model chooses what to do next, and you find out how many steps it takes by running it. In between, you might let the model sort a request into one of three types, then run fixed steps for that type.

Start as low on the dial as the job allows. Each turn upward costs you some ability to predict and debug. Pay that price when you can't know the steps in advance, as when you're hunting for a bug.

We will build a full loop in Chapter 3, because it teaches the most. In Chapter 6 we will turn the dial back down for bigger jobs.

## See it full size: Task Operator

Task Operator is the larger agent this guide sits beside, and its folders follow this split. `brain/` holds the model call, and nearly everything else is shell:

| Folder | Its job | Side |
| --- | --- | --- |
| `brain/` | Sends notes to the model and returns its reply | The way in to the core |
| `agent/` | Runs the loop and enforces the limit | Shell |
| `tools/` | Checks and runs what the model asks for | Shell |
| `contracts/` | Defines what a valid answer looks like | Shell |
| `config/` | Reads and checks the settings | Shell |

Only one file, `brain/llm.py`, talks to the model's API. If you want to know what the model can influence, follow the reply that leaves that file.

## Check yourself

1. Which side should decide when an agent has used too much money?
2. Is a system prompt that says "never read `.env`" part of the safety system?
3. You need to sort support emails into "billing" and "technical", then file each one in the matching folder. How would you split the work?

<details>
<summary>Answers</summary>

1. The shell. "Stop at five dollars" is an exact rule.
2. It helps, because the model won't waste time trying. But the protection has to come from code that refuses to open the file.
3. The model reads the email and picks one of the two labels. The shell checks that the label is one of the two and moves the file.

</details>
