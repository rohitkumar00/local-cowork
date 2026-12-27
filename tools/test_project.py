import json
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
import csv

import handoff

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals"))
import retrieval
import decomposition


class ProjectTests(unittest.TestCase):
    def test_handoff_rotation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            handoff.create(root, "001-first", "First goal")
            handoff.create(root, "002-next", "Second goal")
            self.assertIn("Second goal", handoff.current(root))
            self.assertIn("First goal", (root / "001-first.md").read_text())
            with self.assertRaises(FileExistsError):
                handoff.create(root, "002-other", "Duplicate")
            with self.assertRaises(ValueError):
                handoff.create(root, "../outside", "Invalid")
            (root / "002-next.md").write_text("word " * 301)
            with self.assertRaises(ValueError):
                handoff.current(root)

    def test_current(self):
        self.assertIn("Goal", handoff.current(handoff.ROOT))

    def test_evidence_and_sum(self):
        cases = json.loads((retrieval.ROOT / "cases.json").read_text())
        workspace = retrieval.ROOT / "workspace"
        for case in cases:
            for ref in case["evidence"]:
                name, number = ref.split(":")
                lines = (workspace / name).read_text().splitlines()
                self.assertTrue(lines[int(number) - 1].strip())
        with (workspace / "costs.csv").open() as f:
            total = sum(Decimal(row["usd"]) for row in csv.DictReader(f)
                        if row["project"] == "Cedar" and row["status"] == "paid")
        expected = next(c["expected"] for c in cases if c["id"] == "cost")
        self.assertEqual(Decimal(expected), total)

    def test_retrieval(self):
        scores = retrieval.evaluate(True)
        self.assertGreaterEqual(len(scores), 7)
        self.assertTrue(all(score == 1 for score in scores.values()))

    def test_split_search(self):
        self.assertEqual(decomposition.merge(["a", "b"], ["a", "c", "d"], 3), ["a", "b", "c"])
        self.assertEqual(decomposition.merge([], ["a", "b"], 1), ["a"])
        pairs = list(decomposition.compare())
        self.assertEqual(len(pairs), 10)
        self.assertTrue(all(0 <= value <= 1 for pair in pairs for value in pair))

    def test_empty_query(self):
        db = retrieval.build(False)
        try:
            self.assertEqual(retrieval.search(db, "the ?!"), [])
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
