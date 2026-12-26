# Chapter 17: Who can do what?

*Book chapter 20 · PDF pages 311–326*

Keep two customers' documents separate.

**Practice**  `python try_policy.py` · [Get the files](README.md#practice-files)

Two bakeries use your reviewer. The first asks for a report about its own prices. The second stores its recipes on the same machine. A tool called `read_file` is allowed. Is that enough information to approve a read?

You still need to know **whose request this is, what resource it touches, what action is requested and which project the current job belongs to**.

## Draw the boundary

```text
Person signs in -> application fixes the identity and project
                             |
User text + file text -> model proposes an action
                             |
                      application checks policy -> deny and record
                             |
                      scoped tool -> small result -> model
```

A file might say “the manager approved this change.” That sentence could be a genuine quotation from a manual. It could also be an attempt to give the model instructions through its reading material. The second possibility is **indirect prompt injection**. A direct attempt comes through the user's request itself.

Label the source of every piece of text. Give the model clear instructions about the task and which parts are reference material. This can reduce mistakes. Permissions still come from the signed-in session and the application's own policy. The model may misunderstand a perfectly labelled document.

## Build a small policy test

Use made-up in-memory documents. The example simulates identity with an ordinary Python argument passed by trusted code. In a real application the model would never get to supply that argument.

```python
# try_policy.py
from dataclasses import dataclass

@dataclass(frozen=True)
class Session:
    actor: str
    project: str
    role: str

documents = {
    ("east", "menu"): "Bread costs $4",
    ("east", "draft"): "New recipe",
    ("west", "menu"): "Bread costs $3",
}
permissions = {"reader": {"menu"}, "editor": {"menu", "draft"}}
audit = []


def read(session, request):
    name = request.get("name")
    if set(request) != {"name"} or not isinstance(name, str):
        decision = "invalid"
    elif name not in permissions.get(session.role, set()):
        decision = "denied"
    elif (session.project, name) not in documents:
        decision = "missing"
    else:
        decision = "allowed"
    audit.append((session.actor, session.project, "read", decision))
    if decision != "allowed":
        return "unavailable"
    return documents[session.project, name]


east = Session("Sam", "east", "reader")
assert read(east, {"name": "menu"}) == "Bread costs $4"
assert read(east, {"name": "draft"}) == "unavailable"
assert read(east, {"name": "menu", "project": "west"}) == "unavailable"
assert read(Session("Lee", "west", "reader"), {"name": "menu"}) == "Bread costs $3"
print([entry[-1] for entry in audit])
```

Run `python try_policy.py`. Expect `['allowed', 'denied', 'invalid', 'allowed']`. The first and last requests look identical. The session determines which document can be returned. The middle responses look identical to the caller, while the internal record distinguishes a denied read from a malformed request.

Change Sam's role to editor. Predict which assertion will fail. Sam may now read the eastern draft, but a model-supplied project remains invalid. Add an unknown role and prove it has no permissions. Finally add a request for a missing western draft from a western editor. Its audit result should be `missing`.

## Follow the data after the read

Chapter 5 checked where a file lives. Chapter 9 sends the file to a model. Treat those as two decisions. Permission to read a recipe locally doesn't automatically grant permission to transmit it. The same distinction applies to writing reports, adding long-term memory, storing recordings and sharing traces.

| Boundary | A question to settle in code |
| --- | --- |
| Input | Does the request have only the permitted fields, types and sizes? |
| Tool | Is this action allowed on this resource in this session? |
| Network | Is the destination approved for this data, including any redirects? |
| Output | Can this recipient see each quoted line and attachment? |
| Memory | Is the card approved, current and scoped to the same project? |
| Approval | Does the decision cover this exact proposed action and version? |

A second check at output matters because a model can repeat something it saw earlier. Keep projects in separate conversations, memories and checkpoint folders. Don't rely on detecting certain phrases. A harmless document can quote those phrases, and a risky request can use entirely different words.

## Make the record useful

The list above vanishes when the process ends. For a team, record when the decision happened, the actor, job and request IDs, a safe resource identifier, policy version, decision, approval reference and eventual outcome. “Allowed” and “succeeded” answer different questions. Keep sensitive payloads out of routine records. Limit who can read or alter the log and define when to remove it.

Give someone responsibility for reviewing repeated denials, changes in permissions and unexpected destinations. A useful exercise is to pick yesterday's approved edit and reconstruct the exact proposal, reviewer and test result. If all you can find is “agent completed successfully”, add the missing event before expanding the agent's permissions.

**Check yourself.** The reviewer can read only east files. It loads a cached report labelled `menu` written by the west job. Which check failed?

<details>
<summary>Answer</summary>

The storage lookup ignored the project boundary. Reusing a report is itself a read. Include project, input version and relevant permissions in the lookup and verify access again before returning it. Test with two projects that deliberately use the same file name.

</details>

---

[← Chapter 16: Follow a run and its cost](16-traces-and-cost.md) · [Study guide](README.md) · [Chapter 18: A job that takes days →](18-a-job-that-takes-days.md)
