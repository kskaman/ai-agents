# Chapter 22: Choosing a framework

*Book chapter 25 · PDF pages 407–422*

Test whether a new interface preserves your rules.

**Practice**  `python try_adapter.py` · [Get the files](README.md#practice-files)

Your colleague offers a library that can replace half your pipeline code. Before counting lines, try answering one question. When the second inspection fails halfway through, how do you find the last good result and restart without repeating an approved action?

A **framework** supplies a structure for building and running applications. It can save work on scheduling, model adapters, state and tracing. It also makes decisions about how you represent that work. Use what you've built to inspect those decisions.

## Translate the names into familiar jobs

| You already built | A framework might call it | What to inspect |
| --- | --- | --- |
| `run_agent` | Agent runner or executor | Who can end the loop? |
| `Toolbox` | Tool registry or plugin system | Does execution recheck permissions? |
| `Step` and `Pipeline` | Node, chain or graph | Where is each handoff validated? |
| `JobFolder` | Checkpoint store | Can you read it after a version change? |
| `Memory.page` | Context builder or retriever | Which project and date determine visibility? |
| `show` and `make_change` | Interrupt and resume | Is approval bound to the exact action? |
| Diary and trace | Events, callbacks or spans | Can you join an error to the request that caused it? |

The book discusses several design styles. Its LangChain and LangGraph examples emphasize components and explicit graphs. The AutoGen discussion looks at conversations among agents. The CrewAI discussion starts with roles and tasks. The Semantic Kernel discussion considers integration with a larger application. Treat these as examples of design choices in the book's edition. The experiment below needs no particular release or installation.

## Run the same job through two interfaces

Suppose a library accepts a dictionary with named fields, while your code expects a Pydantic object. An **adapter** is the small piece of code that translates between them. Use a stand-in to find out what you want that boundary to guarantee.

```python
# try_adapter.py
from pydantic import ValidationError
from contracts import Answer


def direct(model, question):
    return Answer.model_validate(model(question))


def through_runner(runner, question):
    envelope = runner({"input": question})
    return Answer.model_validate(envelope["output"])


def compare(raw):
    def fake_model(question):
        return raw

    def fake_runner(request):
        return {"output": fake_model(request["input"])}

    for run, service in [(direct, fake_model), (through_runner, fake_runner)]:
        try:
            print(run.__name__, run(service, "How many rolls?").answer)
        except ValidationError:
            print(run.__name__, "rejected")


compare({"answer": "Six", "confidence": 0.9})
compare({"answer": "Six", "confidence": 90})
```

Run `python try_adapter.py`. Both paths accept “Six” once and reject the malformed score once. Now let the fake runner rename its field to `result`. Only the adapter path raises `KeyError`. The underlying answer is still valid. The envelope changed. Repair one line, rerun the test and consider how many places would need editing if every file knew the framework's field names.

The experiment tests our interface. It says nothing about the quality or speed of an actual library. To evaluate one, replace the fake runner with its real equivalent and repeat the same cases under the same constraints.

## Run a fair trial

Choose one messy job such as Chapter 9's three bakery runs. Keep the same input snapshots, model, prompts, budgets, tools and acceptance checks. Include setup and configuration when comparing effort.

| Trial | Evidence to collect |
| --- | --- |
| Normal run | Accepted findings, calls, wall time, cost |
| Wrong quote | Validation failure and correction before ranking |
| Interrupted inspection | Exactly which completed steps were reused |
| Refused edit | Unchanged file and a visible decision record |
| Tool or model change | Files you had to modify and tests you could reuse |
| Exit test | Whether the prompts, records and tool implementations still work elsewhere |

If a tool saves a day of setup but hides the details needed to repair a failed job, write both facts down. If it supplies a tested scheduler your team would otherwise have to maintain, count that too. A small fixed workflow may need only a library for model calls and validation. A branching workflow with long waits might benefit from a dedicated engine. You can adopt one component at a time.

**Decision exercise.** Would you adopt a runner that retries every failure automatically? Use the examples from Chapters 7 and 15. Retrying a lookup may be useful. Repeating a notification after an unknown delivery result can send it twice. Find out whether you can inspect and disable those retries for individual actions. If you can't, keep that action outside the runner.

---

[← Chapter 21: A tool your team can use](21-a-tool-your-team-can-use.md) · [Study guide](README.md) · [Chapter 23: What changes with the next model? →](23-the-next-model.md)
