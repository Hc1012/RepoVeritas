import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from batch_eval import prepare
from score_predictions import evaluate


class BatchTest(unittest.TestCase):
    def test_round_trip(self):
        for split, size in (("dev", 87), ("test", 207)):
            prompts = prepare(split)
            self.assertEqual(len(prompts), size)
            self.assertTrue(all(set(row) == {"id", "prompt"} for row in prompts))
            with TemporaryDirectory() as d:
                f = Path(d) / "responses.jsonl"
                def write(rows):
                    f.write_text("".join(json.dumps(row)+"\n" for row in rows), encoding="utf8")
                rows = [{"id": x["id"], "response": "Label: supported"} for x in reversed(prompts)]
                write(rows)
                write(prepare(split, f))
                self.assertEqual(evaluate(split, f), evaluate(split))
                rows[0]["response"] = None
                write(rows)
                self.assertIsNone(prepare(split, f)[-1]["label"])
                for invalid in (rows[:-1], rows + rows[:1], [{"id":"bad", "response":""}]):
                    write(invalid)
                    with self.assertRaises(ValueError):
                        prepare(split, f)
