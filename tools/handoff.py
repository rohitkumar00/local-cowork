"""Create a short task handoff or print the current one."""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "handoffs"
NAME = re.compile(r"[0-9]{3,}-[a-z0-9]+(?:-[a-z0-9]+)*\.md")


def current(root):
    name = (root / "CURRENT").read_text().strip()
    if not NAME.fullmatch(name):
        raise ValueError("Invalid handoff pointer")
    content = (root / name).read_text()
    if len(content.split()) > 300:
        raise ValueError("Shorten the active handoff to 300 words")
    return content


def create(root, task, goal):
    name = task + ".md"
    if not NAME.fullmatch(name) or not goal.strip() or len(goal.split()) > 60:
        raise ValueError("Use NNN-task-name and a goal of 1 to 60 words")
    if any(root.glob(task.split("-")[0] + "-*.md")):
        raise FileExistsError("Task number already exists")
    with (root / name).open("x") as out:
        out.write(f"""# {task}

Goal — {goal}

Status — Ready

Read only — TBD

Verified — TBD

Blockers — TBD

Next command — TBD

Done when — TBD
""")
    pointer = root / "CURRENT.tmp"
    with pointer.open("x") as out:
        out.write(name + "\n")
    pointer.replace(root / "CURRENT")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new", nargs=2, metavar=("NNN-slug", "goal"))
    args = parser.parse_args()
    try:
        if args.new:
            create(ROOT, *args.new)
        print(current(ROOT), end="")
    except (ValueError, OSError) as error:
        parser.error(str(error))
