"""Compare one search with two manually decomposed searches at equal line budgets."""
from itertools import combinations
from statistics import mean

from retrieval import build, search

# Rubrics are used only after retrieval. No model generated these subquestions.
QUESTIONS = [
    ("When is Cedar approved to ship?", {"decision.md:2"}),
    ("Who owns release testing for Cedar?", {"decision.md:3"}),
    ("What was the original Cedar launch proposal?", {"launch.md:2"}),
    ("How much did Cedar pay in USD? Use only paid rows.", {"costs.csv:2", "costs.csv:5"}),
    ("What is Cedar's approved budget?", {"launch.md:3"}),
]


def merge(left, right, k):
    ordered = dict.fromkeys(hit for pair in zip_padded(left, right) for hit in pair)
    return list(ordered)[:k]


def zip_padded(left, right):
    for i in range(max(len(left), len(right))):
        yield left[i:i + 1] + right[i:i + 1]


def compare(k=5):
    db = build(True)
    try:
        for (a, refs_a), (b, refs_b) in combinations(QUESTIONS, 2):
            gold = refs_a | refs_b
            direct = search(db, a + " " + b, k)
            split = merge(search(db, a, k), search(db, b, k), k)
            yield tuple(len(gold.intersection(hits)) / len(gold) for hits in (direct, split))
    finally:
        db.close()


if __name__ == "__main__":
    for limit in (3, 5):
        pairs = list(compare(limit))
        single, split = zip(*pairs)
        print(f"{limit} lines, {len(pairs)} pairs, mean recall single={mean(single):.1%} "
              f"split={mean(split):.1%}, split wins={sum(b > a for a, b in pairs)} "
              f"losses={sum(b < a for a, b in pairs)}")
