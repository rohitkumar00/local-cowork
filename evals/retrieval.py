"""Development-only comparison of two FTS5 indexes over the synthetic fixture."""
import json
import re
import sqlite3
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
STOP = set("a an and are as do for how in is its of on only the to use was what when who".split())


def build(contextual):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE VIRTUAL TABLE docs USING fts5(ref UNINDEXED, body, tokenize='porter unicode61')")
    for path in sorted((ROOT / "workspace").iterdir()):
        if path.is_symlink() or path.suffix not in {".md", ".csv"}:
            continue
        lines = path.read_text(encoding="utf8").splitlines()
        for number, line in enumerate(lines, 1):
            if not line.strip():
                continue
            prefix = f"{path.name} {lines[0]} " if contextual and number > 1 else ""
            db.execute("INSERT INTO docs VALUES (?, ?)", (f"{path.name}:{number}", prefix + line))
    return db


def search(db, prompt, k=5):
    words = sorted(set(re.findall(r"[a-z0-9]+", prompt.lower())) - STOP)
    if not words:
        return []
    query = " OR ".join(f'"{word}"' for word in words)
    rows = db.execute("SELECT ref FROM docs WHERE docs MATCH ? ORDER BY rank, ref LIMIT ?", (query, k))
    return [row[0] for row in rows]


def evaluate(contextual, k=5):
    db = build(contextual)
    try:
        # Identical prompts for approve/reject test one retrieval decision.
        scores = {}
        for case in json.loads((ROOT / "cases.json").read_text()):
            gold = set(case["evidence"])
            if not gold or case["prompt"] in scores:
                continue
            hits = search(db, case["prompt"], k)
            scores[case["prompt"]] = (case["id"], len(gold.intersection(hits)) / len(gold))
        return dict(scores.values())
    finally:
        db.close()


if __name__ == "__main__":
    for label, mode in [("line", False), ("filename + heading + line", True)]:
        for k in (2, 5):
            results = evaluate(mode, k)
            print(label, results, f"mean recall@{k} = {mean(results.values()):.2%}")
