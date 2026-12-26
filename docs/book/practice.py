"""Copy the guide's named Python examples through one chapter into a NEW folder."""

import argparse
import re
from pathlib import Path

BOOK = Path(__file__).resolve().parent
LISTING = re.compile(r"^```python\n(# ([a-z][a-z0-9_]*\.py)\n.*?)^```$", re.MULTILINE | re.DOTALL)


def examples(through):
    scripts = {}
    for number in range(1, through + 1):
        (chapter,) = BOOK.glob(f"{number:02}-*.md")
        for code, name in LISTING.findall(chapter.read_text(encoding="utf-8")):
            compile(code, name, "exec")
            scripts[name] = code
    # Early demonstrations use older signatures of run_agent.
    if through >= 4:
        del scripts["try_loop.py"], scripts["try_stuck.py"]
    if through >= 5:
        del scripts["try_repair.py"]
    return scripts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chapter", type=int, choices=range(1, 24))
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    scripts = examples(args.chapter)
    try:
        args.destination.mkdir(parents=True)
    except FileExistsError:
        parser.error("Choose a new folder so that your practice files stay intact.")
    for name, code in scripts.items():
        with (args.destination / name).open("x", encoding="utf-8") as output:
            output.write(code)
    print(f"Copied {len(scripts)} examples to {args.destination}. No example was run.")


if __name__ == "__main__":
    main()
