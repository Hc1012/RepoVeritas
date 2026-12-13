"""Score saved RepoVeritas predictions with the original metrics. No model or API needed."""
import argparse
import json
from pathlib import Path

from baseline_eval import LABELS, load_split, report

ROOT = Path(__file__).resolve().parent


def read_predictions(path, expected):
    """Require full coverage. Explicit JSON null records a failed parse."""
    predictions = {}
    with Path(path).open(encoding="utf-8-sig") as src:
        for i, line in enumerate(src, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError as exc:
                raise ValueError(f"Line {i}: invalid JSON") from exc
            if not isinstance(row, dict) or set(row) != {"id", "label"}:
                raise ValueError(f"Line {i}: expected exactly id and label")
            key, label = row["id"], row["label"]
            if not isinstance(key, str) or key not in expected:
                raise ValueError(f"Line {i}: unknown ID {key!r}")
            if key in predictions:
                raise ValueError(f"Line {i}: duplicate ID {key!r}")
            if label is not None and label not in LABELS:
                raise ValueError(f"Line {i}: invalid label for {key}")
            predictions[key] = label
    missing = set(expected) - predictions.keys()
    if missing:
        raise ValueError(f"Missing {len(missing)} prediction(s), including {min(missing)}")
    return predictions


def evaluate(split, path=None):
    items, gold = load_split(ROOT / f"{split}_public.jsonl", ROOT / f"{split}_gold_labels.jsonl")
    preds = (read_predictions(path, gold) if path is not None
             else {key: "supported" for key in gold})
    return [(gold[item["id"]]["label"], preds[item["id"]], item["task_family"])
            for item in items]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["test", "dev"], default="test")
    parser.add_argument("--predictions", type=Path, help="JSONL of id and label, default: always supported")
    parser.add_argument("--out", type=Path, help="Optional new file for JSON metrics")
    args = parser.parse_args()
    try:
        rows = evaluate(args.split, args.predictions)
        metrics = report(args.predictions.name if args.predictions else "majority", rows)
        if args.out:
            with args.out.open("x", encoding="utf-8") as out:
                json.dump(dict(metrics, split=args.split), out, indent=2)
                out.write("\n")
    except (KeyError, OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
