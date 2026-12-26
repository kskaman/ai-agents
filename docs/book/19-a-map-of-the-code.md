# Chapter 19: Give the agent a map of the code

*Book chapter 22 · PDF pages 347–360*

Follow callers before judging a function.

**Practice**  `python try_map.py` · [Get the files](README.md#practice-files)

“Can a discount make the checkout total negative?” You could read every file in the bakery. Or you could find where the total is calculated, follow the callers and inspect the inputs. Which approach still works if the project grows to 20,000 files?

A **repository** is the collection of code, tests, configuration and history for a project. A useful map gives the model enough structure to choose the next file. Think of a table of contents that also tells you which chapters refer to one another.

## Start with the smallest useful map

Python's `ast` module turns source into a tree of language elements. A function definition is a node with a name and a line number. An import is a node describing a dependency. We can inspect these without importing or running the project.

Use a fresh exercise folder. `set_up()` recreates the sample bakery and resets its cards. The script reads the collected files locally and gives the reader only a short outline and matching lines.

```python
# try_map.py
import ast
from bakery import SHOP, set_up
from reviewer import collect, search_tool


def outline(file):
    tree = ast.parse(file.text, filename=file.name)
    functions = []
    imports = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(f"{node.name}@{node.lineno}")
        elif isinstance(node, ast.ImportFrom):
            imports.append(node.module or ".")
        elif isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
    return f"{file.name} defines {functions} imports {imports}"


if __name__ == "__main__":
    set_up()
    files, skipped = collect(SHOP)
    for file in files:
        try:
            print(outline(file))
        except SyntaxError:
            print(file.name, "outline unavailable")
    print("Skipped:", skipped)
    print(search_tool(files).function("discount"))
```

Run `python try_map.py`. The first few lines should look like this.

```text
login.py defines [] imports []
main.py defines ['checkout@4'] imports ['orders']
orders.py defines ['total@1'] imports []
Skipped: []
```

The empty outline for `login.py` is instructive. The file contains a module-level assignment. Our map lists only functions and imports. An empty outline cannot prove an empty file. For a task about configuration, extend the map to include assignment **names**, keeping private values out of the summary.

## Follow the arrows both ways

```text
main.py -> imports orders -> orders.py
checkout(...)             -> total(...)
```

Starting with `main.py`, a **dependency** is something it needs, such as `orders`. Starting with `orders.py`, an **importer** is a file that uses it, such as `main.py`. Before changing a function, look in both directions. What does it assume about its inputs, and who supplies them?

The search finds the subtraction in orders and the limit in main. For ordinary numeric inputs with a nonnegative basket total, a discount of 15 on a basket of 10 becomes 10 at checkout. The result is zero. Calling `total([10], 15)` directly still returns −5. We now have a precise conclusion about the checkout route and a separate question about the function's contract.

Try the arithmetic without executing any downloaded project code.

```python
for discount in [3, 10, 15, -2]:
    basket = 10
    print(discount, basket - discount, basket - min(discount, basket))
```

The last row gives 12 twice. A negative discount increases the price. Is that a fee, or invalid input? A code map can't answer a product question. Save it for the person who owns the requirement.

## Make the briefing depend on the question

| Task | Start with | Next tool | Evidence to return |
| --- | --- | --- | --- |
| Explain checkout totals | Function names and imports | Search for `total(` and inspect callers | The relevant lines and two worked inputs |
| Document the public interface | Modules and exported names | Read signatures and tests | Examples of valid calls |
| Investigate slow checkout | Entry points and dependencies | Locate repeated work, then measure | Timings on a repeatable input |

For a large project, first summarize the packages. Expand one package into files, one file into definitions, then request the specific lines around a definition. Reserve space for the answer. With an illustrative budget of 8,000 tokens, spending 1,000 on the question and tools, 1,000 on the map and 2,000 on the answer leaves 4,000 for evidence. Tell the model when a search was truncated.

Our `collect` still reads all eligible text into Python memory. We saved space in the model's input. A larger implementation can index files locally once, update changed entries and read full text only on demand. A syntax error, a dynamic import or a renamed alias can leave gaps. Keep the map tied to a specific revision.

## A test for stale reviews

After `try_map.py` finishes, add a second caller in the disposable bakery that uses `total` directly. Search for `total(` again without calling `set_up()`. The original function hasn't changed, but its callers have. A checkpoint keyed only by `orders.py` now misses an important change.

For this tiny project a conservative fix is to include the whole project revision in each inspection's fingerprint. On a large project track the inputs actually used, including search scope. A search that used to find nothing can acquire a new match when a file is added. Recording just the old hits misses that case.

**Checkpoint.** Explain the difference between “the map didn't show a caller,” “the search found no caller in the collected files,” and “there are no other callers.” Only the middle claim describes exactly what this experiment can establish.

---

[← Chapter 18: A job that takes days](18-a-job-that-takes-days.md) · [Study guide](README.md) · [Chapter 20: From a request to a checked project →](20-from-request-to-project.md)
