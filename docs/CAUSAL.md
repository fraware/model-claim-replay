# The same score on different rows

[Compare the tied models](https://fraware.github.io/model-claim-replay/causal.html) · [Local file scorer](https://fraware.github.io/model-claim-replay/local.html) · [Compact evidence](../website/causal.json) · [Reconstruction](../scripts/causal_replay.py)

BIG-G 422M and 2B each earned 95 points on 190 causal judgment items. Both were correct on 38, each alone was correct on 57, and both were wrong on 38. Their decisions differed on 114 items (60%). The 422M model chose Yes on 174 items and 2B chose Yes on 62. The answer key contains 99 Yes labels. Much of the disagreement reflects different answer frequencies. The counts alone establish neither complementary reasoning skills nor a deployable routing advantage.

## Scope and selection

We used the [BIG-bench public results](https://github.com/google/BIG-bench/tree/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/benchmark_tasks/causal_judgment/results). We selected the archived dense BIG-G family at temperature zero with zero demonstrations, retaining all twelve available model sizes. The unit is a published model/task/configuration score. These twelve records reuse the same task and model family. The registry also covers two unresolved vendor claims and one retrained digits classifier.

We chose the 50% example retrospectively. Of the 66 unordered comparisons, four tie exactly. Here is every tie, with disagreements recomputed after removing all four conflicting rows as a sensitivity check.

| Pair | Correct per model | Both correct | Disagree / 190 | Disagree / 186 |
|---|---:|---:|---:|---:|
| [16M and 244M](https://fraware.github.io/model-claim-replay/causal.html?a=16m&b=244m) | 93 | 32 | 122 | 120 |
| [16M and 4B](https://fraware.github.io/model-claim-replay/causal.html?a=16m&b=4b) | 93 | 66 | 54 | 52 |
| [244M and 4B](https://fraware.github.io/model-claim-replay/causal.html?a=244m&b=4b) | 93 | 25 | 136 | 132 |
| [422M and 2B](https://fraware.github.io/model-claim-replay/causal.html?a=422m&b=2b) | 95 | 38 | 114 | 112 |

These are descriptive archive observations. We make no priority claim for identifying duplicates, no inference about current models and no claim that these pairs constitute independent trials.

## What was reproduced

Each archived response contains two conditional log probabilities in Yes, No order. The [official multiple-choice rule](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/api/task_metrics.py#L28-L43) looks up the reference weight of the maximum-scoring option and averages over rows. All weights here are binary. All 2,280 option pairs have distinct finite scores. The reconstruction rejects ties outside this sample rather than guessing the official tie procedure. It uses neither the recorded correctness flags nor the published totals to select an answer. It checks both afterwards.

| Model size | 2M | 16M | 53M | 125M | 244M | 422M | 1B | 2B | 4B | 8B | 27B | 128B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Correct out of 190 | 88 | 93 | 102 | 94 | 93 | 95 | 98 | 95 | 93 | 91 | 86 | 100 |

Every quotient equals its published multiple_choice_grade at full stored precision. This is a complete scoring reproduction from archived responses. It establishes no fresh inference, provider authenticity, model weight identity or reproduction of other metrics.

## Source history and label conflicts

A direct comparison to the later task version failed at zero-based row 1. The [upstream correction](https://github.com/google/BIG-bench/commit/53b2fcfa4160b5c8c22e8b399dbf01f3bce2330c) changed a word in that row. The [historical task](https://github.com/google/BIG-bench/blob/f4a96afb2f431f0974db9b61f7bc9fc2304de08a/bigbench/benchmark_tasks/causal_judgment/task.json) matches every formatted input in all twelve zero-shot logs. Matching content does not establish the exact source checkout used for inference.

[Gabriel Stanovsky reported the red-wire and hedgehog conflicts in BIG-Bench Hard in 2022](https://github.com/suzgunmirac/BIG-Bench-Hard/issues/3). Mirac Suzgun confirmed their upstream origin in 2023. The row indices below refer to the historical BIG-bench task.

There are 188 distinct prompt strings. The pairs 166/167 and 182/184 have identical input bytes within each pair and opposing labels. The study comments are outside the prompt. Any deterministic binary function of the prompt alone must lose one point on each pair, giving a maximum of 188/190 for that class of predictors. Row-aware or stochastic policies are outside this bound. Each archived run supplies equal probability vectors within each pair. The official replay preserves all rows.

## Rebuild on Linux

Run from the repository root with Python 3.10+ and lrzip installed. Allow about 150 MiB temporary space. The first run downloads pinned public evidence. The second runs offline. Neither executes upstream code or issues model requests.

```bash
python scripts/causal_replay.py .runs/bigbench --download
python scripts/causal_replay.py .runs/bigbench
```

[Input hashes](../scripts/causal_sources.json) cover the compressed archive, both task snapshots, the metric implementation and twelve separate published results. The script compares the derived report and all twelve manifests byte for byte. It reads named archive members in memory. Upstream availability and trust in this checkout are assumptions. For independent replication, retrieve the sources directly, align each prompt and its label by occurrence, select the maximum option and recompute each count before looking at our derived evidence.

## Replay your own files

Use UTF-8 JSON Lines. Each line is a two-element array of strings containing a nonempty ID and a value. Include one row per planned task in the key and at most one response per ID. The browser uses exact equality with no trimming, case folding, Unicode normalization, parser or judge. Empty answer strings are graded. Missing IDs stay outside the graded denominator. The browser rejects duplicate or unknown IDs. It withholds full accuracy for incomplete coverage. The aggregate export includes SHA-256 hashes of both input files and no task strings. Keep the two files to reproduce the calculation. This local tool does not verify the provenance or completeness of a supplied key.

**Attribution.** Srivastava et al., [Beyond the Imitation Game](https://arxiv.org/abs/2206.04615), BIG-bench contributors, 2022. [Upstream terms](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/LICENSE). We extracted choice scores and numeric labels, replaced prompt text with hashes, and computed overlap. Benchmark material should stay out of training corpora.
