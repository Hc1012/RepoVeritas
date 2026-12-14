# RepoVeritas

**Joseph Chames** · Code verification · 294 labelled Python examples

Can a model recognise when the visible code leaves a question open? A model that always says *supported* gets **133 of 207** test items right. It misses all **44** cases where the evidence is insufficient.

[Dataset card](RepoVeritas_dataset_card.md) · [Results and limitations](RepoVeritas_results.md) · [Scoring script](score_predictions.py)

## Try it locally

Use Python 3.10 or later from the repository root. The scorer only needs the standard library.

```sh
python score_predictions.py
```

This runs the majority baseline. Expect accuracy **0.643**, macro-F1 **0.261** and insufficient-F1 **0.000**. The confusion matrix shows where those 44 claims went.

## Evaluate a model without sharing an API key

Start on dev. The [batch adapter](batch_eval.py) exports only IDs and zero-shot prompts from the public inputs. It never sends data to a service. Run the prompts with your own inference code and save one JSON object per line in `responses.jsonl`. Keep the original ID and put the model's raw text in `response`. Use JSON null for a failed request.

```sh
python batch_eval.py --split dev --out prompts.jsonl
# After running the prompts with your model
python batch_eval.py --split dev --responses responses.jsonl --out predictions.jsonl
python score_predictions.py --split dev --predictions predictions.jsonl --out scores.json
```

Rows may be out of order. Missing, unknown and duplicate IDs stop conversion. The original parser prefers an explicit label and otherwise uses the last standalone label word. Inspect ambiguous outputs before freezing your evaluation. Unparsed responses remain null. Keep prompt, model version, decoding settings and failure counts with your scores. Use fresh output paths and switch all three commands to `test` only after freezing those choices.

## What counts as evidence?

Each example pairs a claim with a function body or a diff. The label depends only on what a reviewer can see in that excerpt.

- **Supported** means the visible evidence establishes the claim.
- **Contradicted** means the evidence rules it out.
- **Insufficient** means the evidence is relevant but leaves the answer open.

For example, suppose a function returns `normalise(name)`. A claim that it calls `normalise` is supported. A claim that it returns a fixed literal without calling anything is contradicted. Whether it removes accents is insufficiently evidenced without the helper implementation. This is an illustrative example outside the dataset.

## Selected test results

| model | accuracy | insufficient-F1 | supported-F1 |
|---|---|---|---|
| majority baseline | 0.643 | 0.000 | 0.782 |
| Qwen2.5-0.5B | 0.638 | 0.000 | 0.781 |
| Qwen2.5-7B | 0.647 | 0.438 | 0.783 |
| **Claude Opus 4.8** | 0.860 | **0.657** | 0.923 |

The two Qwen models have similar accuracy. Their ability to recognise insufficient evidence differs sharply. In the recorded Opus run, 23 of 44 insufficient cases were recognised and 21 received a definite verdict. These comparisons apply to the tested models, split and prompt.

## The dataset

294 human-labeled items across two task families:

- **`docstring_function`** — claim = a function's docstring first sentence; evidence = the function body
- **`commit_diff`** — claim = a commit subject line; evidence = the Python diff

| | supported | insufficient | contradicted | total |
|---|---|---|---|---|
| docstring_function | 81 | 40 | 17 | 138 |
| commit_diff | 108 | 23 | 25 | 156 |
| **total** | **189** | **63** | **42** | **294** |

Evidence-bound split into `dev` (87) and `test` (207). Sources: CodeSearchNet (docstrings) and eight major Python repositories — django, scikit-learn, pandas, numpy, ansible, requests, flask, scrapy (commits).

## Reliability

An independent second rater labelled a blind, evidence-deduplicated slice of 60 items. The raters agreed on 52. Cohen’s κ was 0.800 overall and 0.775 for insufficient versus the other two labels. The slice was stratified by task and label. It does not give a second judgement on every item.

## Score your own model

1. Use [dev inputs](dev_public.jsonl) to design your prompt. Keep gold labels away from the model. Freeze the setup before looking at test results.
2. Run your model on the [test inputs](test_public.jsonl). Save one JSON object per line with exactly two fields, `id` and `label`. For example, the following shows the file format with an arbitrary prediction.

```json
{"id":"rv_test_000001","label":"supported"}
```

3. Include every ID in the chosen split exactly once, in any order. Use `supported`, `contradicted` or `insufficient`. Use JSON `null` for a failed parse. It counts as an error. Missing rows, duplicates and unknown IDs or labels stop scoring.
4. Run one of these commands. The optional JSON summary must use a new filename.

```sh
python score_predictions.py --split test --predictions predictions.jsonl --out metrics.json
python score_predictions.py --split dev --predictions dev_predictions.jsonl
```

Report insufficient-F1 alongside macro-F1, per-class scores, sample size and unparseable count. A null output is a format failure. Predicting *insufficient* is a substantive classification.

### Run the model harness

[baseline_eval.py](baseline_eval.py) builds prompts, parses responses and scores against `*_gold_labels.jsonl`. These examples are offline. The second checks the few-shot input path with four development examples. The random predictor ignores prompt content.

```sh
python baseline_eval.py --public test_public.jsonl --gold test_gold_labels.jsonl --model random
python baseline_eval.py --public test_public.jsonl --gold test_gold_labels.jsonl --model majority --fewshot 4 --dev dev_gold_labels.jsonl --dev-public dev_public.jsonl --limit 5
python -m unittest test_evaluation
```

To generate responses, replace `majority` with `hf:<model>`, `openai:<model>` or `anthropic:<model>` and install the matching libraries. Hosted calls send the prompt to that provider and may cost money. Start with `--limit 5` to check the format. The published comparison used zero examples and the full test split. The notebooks document the original runs, including generation settings that can differ from the generic adapters.

## Repository contents

| file | what it is |
|---|---|
| `test_public.jsonl`, `dev_public.jsonl` | benchmark inputs (no labels) |
| `test_gold_labels.jsonl`, `dev_gold_labels.jsonl` | answer labels (`label` only; provenance withheld) |
| `rejects_audit.jsonl` | 84 excluded out-of-scope items (transparency) |
| `export_manifest.json` | provenance: input SHA256, seed, split/label counts |
| `baseline_eval.py` | prompt and model harness |
| `score_predictions.py`, `test_evaluation.py` | offline scoring and regression tests |
| `repoveritas_baseline_sweep.ipynb`, `repoveritas_frontier_eval.ipynb` | reproducibility notebooks |
| `kappa_slice.py`, `rater_label.py`, `RepoVeritas_rater_packet.md` | reliability + annotation methodology |
| `RepoVeritas_dataset_card.md` | full dataset card |
| `RepoVeritas_results.md` | full results write-up |

To keep the benchmark sound, item provenance (rationale, mutation metadata, and the public-ID→source map) is intentionally withheld; only the answer label is released.

## Limitations

The dataset covers Python only. Supported examples make up 189 of 294 items. Of 42 contradicted claims, 36 came from deliberately altering an original claim. One person labelled the full set. Public labels also make contamination possible in future evaluations.

## Related work

RepoVeritas relates to recent work on sufficiency verification in LLM grounding (e.g. Chlon et al., arXiv:2509.11208).

## Citation

```bibtex
@misc{repoveritas2026,
  title  = {RepoVeritas: A Three-Way Code-Grounding Benchmark with an Abstention Class},
  author = {Joseph Chames},
  year   = {2026},
  url    = {https://github.com/Hc1012/RepoVeritas}
}
```


