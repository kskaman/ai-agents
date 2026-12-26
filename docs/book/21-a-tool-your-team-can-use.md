# Chapter 21: A tool your team can use

*Book chapter 24 · PDF pages 385–402*

Preview and run a shared procedure.

**Practice**  `python try_map.py` → `python team_review.py list`, then try the commands below · [Get the files](README.md#practice-files)

A colleague wants to run your bakery review. They see dozens of Python files, three job folders and a script called `tonight.py`. Which command is safe to try? Does it send code anywhere? Will it reuse your results?

These are questions the interface should answer before anyone has to read the implementation.

## Separate a procedure from a permission

In the book, a **skill** is a reusable procedure with a name, a description and a clear way to tell when it's useful. A **registry** is the list of procedures your program can find. A **manifest** selects a set for one project. A **rule** applies across jobs. A permission check enforces the limits.

Here is a small skill someone could review alongside the code.

| Part | Bakery example |
| --- | --- |
| Name | `review-discounts` |
| Use when | A change touches checkout totals or discounts |
| Inputs | Project snapshot, discount policy and sample baskets |
| Process | Identify callers, compare the implementation with examples, record mismatches |
| Constraints | Read only. Use synthetic examples. Flag missing policy decisions |
| Result | A report with observed values, expected values, locations and skipped checks |
| Owner | The checkout maintainer |

If the procedure grows, keep the common steps short and put long examples in a separate reference file. “Do all engineering work” is too broad to choose reliably. A narrow name makes a missing skill or an incorrect selection easier to notice.

## Give a teammate a safe first command

Build a tiny command-line interface. A **dry run** previews the work. This version runs only local, prewritten checks. Importing Chapter 20's file directly would also run its demonstration, so here we use Chapter 19's map module, whose demonstration is protected by a main guard.

```python
# team_review.py
import argparse
from pathlib import Path

from reviewer import collect
from try_map import outline


def report(files):
    for file in files:
        try:
            print(outline(file))
        except SyntaxError:
            print("Outline unavailable:", file.name)


def count(files):
    print("Source characters:", sum(len(file.text) for file in files))


REGISTRY = {"outline": report, "size": count}
PROFILES = {"basic": {"size"}, "review": {"size", "outline"}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["list", *REGISTRY])
    parser.add_argument("folder", nargs="?", type=Path)
    parser.add_argument("--profile", choices=PROFILES, default="basic")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    allowed = PROFILES[args.profile]
    if args.action == "list":
        print(", ".join(sorted(allowed)))
        return
    if args.action not in allowed:
        parser.error("Action unavailable for this profile")
    if args.folder is None or not args.folder.is_dir():
        parser.error("Supply a project folder")
    print(args.action, args.folder.resolve(), "local read only")
    if args.dry_run:
        return
    files, skipped = collect(args.folder)
    REGISTRY[args.action](files)
    print("Skipped:", skipped)


if __name__ == "__main__":
    main()
```

Create the sample bakery with `python try_map.py` in a fresh folder, then try these commands.

```text
python team_review.py list
python team_review.py list --profile review
python team_review.py outline bakery --profile review --dry-run
python team_review.py outline bakery --profile review
```

The first command lists `size`. The second adds `outline`. The third prints the selected action and resolved folder and stops before opening source files. The fourth prints the map. Drop `--profile review` from the last command. You should get a clear error before the scan.

The caller can choose a profile here. That makes profiles a convenience for selecting features. A trusted session must still determine access, as in Chapter 17: A live version should preview the model, file scope, expected charge limit, intended writes and approval points.

## Share the defaults without losing local decisions

Imagine two shops share review procedures. Both need source maps. Only one has a mobile app.

1. Put the shared procedures, templates and tests in a versioned foundation maintained by the team.
2. Select a profile for each project. Record which version was installed and let a preview show what would change.
3. Keep local conventions separate. If a local skill has the same name as a shared one, make the selected source visible. Never let an unexplained override weaken permissions.
4. Try an upgrade in two sample projects. Check that local files survive, the intended profile is active and old results can still be read or migrated.

A team can distribute the same material in a package or a tool-specific plugin. The important questions are who reviews changes, how users discover them and how to return to the previous version after a regression.

## Decide where automation belongs

| Trigger | Useful first result | Keep under human control |
| --- | --- | --- |
| New issue | Suggested category and missing information | Changing priority or contacting a customer |
| Pull request | A report on the changed files with evidence | Approval and merging |
| Nightly schedule | A status note, costs and newly observed findings | Changes to the live project |

Start with a report that a maintainer compares with their own judgement. If the tool becomes a required check, decide in advance what a timeout, unavailable model or missing permission means. A partial review should have a distinct outcome from a clean review. Give automation only the access it needs, especially when reviewing contributions from outside the team.

**Try it.** Give the two command examples to someone who hasn't read these notes, or close the guide and try them tomorrow. Can you discover what runs, preview its scope, recognize a refusal and identify who should fix it? Each missing answer suggests a useful improvement to the interface.

---

[← Chapter 20: From a request to a checked project](20-from-request-to-project.md) · [Study guide](README.md) · [Chapter 22: Choosing a framework →](22-choosing-a-framework.md)
