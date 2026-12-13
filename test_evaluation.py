"""Run with python -m unittest test_evaluation. All data stays local."""
import json
import tempfile
import unittest
from pathlib import Path

import baseline_eval as baseline
from score_predictions import ROOT, evaluate, read_predictions


class EvaluationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "predictions.jsonl"

    def write(self, data):
        self.path.write_text("".join(json.dumps(row) + "\n" for row in data), encoding="utf-8")

    def test_baselines(self):
        for split, count, correct in [("test", 207, 133), ("dev", 87, 56)]:
            rows = evaluate(split)
            self.assertEqual(len(rows), count)
            _, per, acc, _ = baseline.score(rows)
            self.assertEqual(acc, correct / count)
            self.assertEqual(per["insufficient"][2], 0)

    def test_reversed_ids_and_explicit_parse_failure(self):
        gold = baseline.load_gold(ROOT / "test_gold_labels.jsonl")
        data = [dict(id=key, label=row["label"]) for key, row in reversed(list(gold.items()))]
        self.write(data)
        self.assertEqual(baseline.score(evaluate("test", self.path))[2:], (1, 1))
        data[0]["label"] = None
        self.write(data)
        cm, _, acc, _ = baseline.score(evaluate("test", self.path))
        self.assertEqual(acc, 206 / 207)
        self.assertEqual(sum(cm[c, "??"] for c in baseline.LABELS), 1)

    def test_malformed_coverage(self):
        one = dict(id="a", label="supported")
        for invalid in ([], [one, one], [dict(one, id="b")], [dict(one, label="yes")],
                        [{"id": "a"}], [dict(one, extra=True)]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.write(invalid)
                read_predictions(self.path, {"a"})

    def test_invalid_json(self):
        self.path.write_text("{\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Line 1"):
            read_predictions(self.path, {"a"})

    def test_dev_examples_include_evidence_and_labels(self):
        items, gold = baseline.load_split(ROOT / "test_public.jsonl", ROOT / "test_gold_labels.jsonl")
        args = ROOT / "dev_public.jsonl", ROOT / "dev_gold_labels.jsonl", 4, gold
        shots = baseline.load_examples(*args)
        self.assertEqual(shots, baseline.load_examples(*args))
        self.assertEqual(len(shots), 4)
        prompt = baseline.build_prompt(items[0], shots)
        for shot in shots:
            self.assertIn(shot["claim"], prompt)
            self.assertIn(shot["evidence_spans"][0], prompt)
            self.assertIn("Label: " + shot["label"], prompt)

    def test_overlap_and_wrong_split(self):
        dev = ROOT / "dev_public.jsonl"
        gold = ROOT / "dev_gold_labels.jsonl"
        with self.assertRaisesRegex(ValueError, "overlap"):
            baseline.load_examples(dev, gold, 1, baseline.load_gold(gold))
        with self.assertRaisesRegex(ValueError, "matching"):
            baseline.load_split(dev, ROOT / "test_gold_labels.jsonl")

    def test_duplicate_and_inconsistent_gold(self):
        rows = baseline.load_public(ROOT / "dev_gold_labels.jsonl")
        self.write(rows + rows[:1])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            baseline.load_gold(self.path)
        rows[0]["task_family"] = "different"
        self.write(rows)
        with self.assertRaisesRegex(ValueError, "family"):
            baseline.load_split(ROOT / "dev_public.jsonl", self.path)


if __name__ == "__main__":
    unittest.main()
