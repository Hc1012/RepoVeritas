"""Export zero-shot prompts or convert saved model responses to scorer input."""
import argparse
import json
from pathlib import Path

from baseline_eval import build_prompt, load_public, parse_label

ROOT = Path(__file__).resolve().parent


def prepare(split, responses=None):
    items = load_public(ROOT / f"{split}_public.jsonl")
    ids = [x["id"] for x in items]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate public ID")
    if responses is None:
        return [{"id": x["id"], "prompt": build_prompt(x)} for x in items]
    parsed = {}
    for i, row in enumerate(load_public(responses), 1):
        if not isinstance(row, dict) or set(row) != {"id", "response"}:
            raise ValueError(f"Row {i} must have exactly id and response")
        key, text = row["id"], row["response"]
        if key not in ids or key in parsed:
            raise ValueError(f"Unknown or repeated ID at row {i}")
        if text is not None and not isinstance(text, str):
            raise ValueError(f"Invalid response at row {i}")
        parsed[key] = parse_label(text)
    if len(parsed) != len(ids):
        raise ValueError(f"Missing {len(ids) - len(parsed)} responses")
    return [{"id": key, "label": parsed[key]} for key in ids]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--responses", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        rows = prepare(args.split, args.responses)
        with args.out.open("x", encoding="utf8") as dest:
            for row in rows:
                print(json.dumps(row), file=dest)
        print(f"Wrote {len(rows)} rows to {args.out}")
        if args.responses:
            print("Unparsed responses:", sum(x["label"] is None for x in rows))
    except (OSError, ValueError) as error:
        parser.error(str(error))
