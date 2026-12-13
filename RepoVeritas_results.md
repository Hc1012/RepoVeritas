# RepoVeritas v1 · Baseline results

The question is whether a model can tell when a code excerpt leaves a claim undecided. The test set contains **207 items** with 133 supported, 30 contradicted and 44 insufficient labels. The other 87 items form the development split.

## Protocol

The model runs used a fixed zero-shot instruction to reason from the visible code and finish with a label. Unparseable outputs count as errors. The 7B Qwen model used 4-bit NF4 quantisation. The tables retain the original reported scores. The [offline scorer](score_predictions.py) reproduces the majority baseline and accepts new predictions. The [open-model notebook](repoveritas_baseline_sweep.ipynb) and [Opus notebook](repoveritas_frontier_eval.ipynb) describe the model runs.

## Test results

| model | accuracy | macro-F1 | supported-F1 | contradicted-F1 | **insufficient-F1** | unparseable |
|---|---|---|---|---|---|---|
| *majority* | 0.643 | 0.261 | 0.782 | 0.000 | **0.000** | 0 |
| *uniform random* | 0.357 | 0.316 | 0.490 | 0.270 | **0.188** | 0 |
| Qwen2.5-0.5B | 0.638 | 0.260 | 0.781 | 0.000 | **0.000** | 2 |
| Qwen2.5-1.5B | 0.609 | 0.337 | 0.762 | 0.128 | **0.120** | 2 |
| Qwen2.5-3B | 0.415 | 0.386 | 0.528 | 0.229 | **0.400** | 31 |
| Qwen2.5-7B | 0.647 | 0.523 | 0.783 | 0.348 | **0.438** | 0 |
| **Claude Opus 4.8** | **0.860** | **0.799** | 0.923 | 0.817 | **0.657** | 0 |

## Why accuracy needs context

Qwen2.5-0.5B and 7B differed by only 0.009 in accuracy, yet insufficient-F1 rose from 0.000 to 0.438. The smaller model returned *supported* on 205 items. The other two outputs could not be parsed. A supported-F1 near 0.78 is achievable here by predicting the majority class on every item.

The 3B model had 31 unparseable outputs, around 15% of the split. Its supported-F1 was 0.528. The generation budget and parser may have affected these results. The run cannot isolate the effect of model size.

## Where a definite answer was unwarranted

On the **44 insufficient** items, the recorded Claude Opus 4.8 run produced the following decisions.

| Model decision | Items | Share |
|---|---:|---:|
| Insufficient | 23 | 52.3% |
| Supported | 13 | 29.5% |
| Contradicted | 8 | 18.2% |

In **21 of 44 cases (47.7%)** the model reached a definite verdict. That is a recall problem on this class. Of the 26 items it called insufficient, 23 were correct (precision 0.885). Its supported-F1 exceeded insufficient-F1 by 0.266. These are classification metrics. They do not measure probability calibration.

## Differences between task families

| model | docstring insufficient-F1 | commit insufficient-F1 |
|---|---|---|
| Qwen2.5-0.5B | 0.000 | 0.000 |
| Qwen2.5-1.5B | 0.176 | 0.000 |
| Qwen2.5-3B | 0.535 | 0.232 |
| Qwen2.5-7B | 0.556 | 0.182 |
| **Claude Opus 4.8** | **0.760** | **0.400** |

The test split has **28** insufficient docstring examples and **16** insufficient commit examples. The Opus run performed better on the former. The small counts and different construction of the tasks limit what this comparison can explain. The 23 insufficient commits reported in the [dataset card](RepoVeritas_dataset_card.md) include seven development items.

## Limits

- Of the 42 contradicted examples across both splits, 36 were constructed by mutating an original claim. The Opus run caught 29 of 30 test contradictions, which may reflect the kinds of changes used.
- These results describe a specific Python dataset and prompt. One model outside the Qwen family cannot establish how other model families or prompting methods would perform.
- Source provenance is withheld. The [evaluation instructions](README.md#score-your-own-model) distinguish scoring saved predictions from running a model again.
