# Model Claim Replay

**Audit AI benchmark claims. Replay the evidence.**

[![Tests](https://github.com/fraware/model-claim-replay/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/fraware/model-claim-replay/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-555555)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-555555)](LICENSE)

[Live explorer](https://fraware.github.io/model-claim-replay/) · [Documentation](docs/README.md) · [Contributing](CONTRIBUTING.md)

Check which parts of a published benchmark result you can reproduce. Trace the source data, inspect excluded tasks and recompute scores from disclosed answers.

## Same score, 114 different answers

[Compare the two runs](https://fraware.github.io/model-claim-replay/causal.html) · [Check your own files locally](https://fraware.github.io/model-claim-replay/local.html) · [Rebuild the scores](docs/CAUSAL.md)

BIG-G 422M and 2B each scored 95/190 on BIG-bench causal judgment. Only 38 correct answers were shared. All 12 dense zero-shot scores at temperature zero reproduced from archived log probabilities. Two pairs of identical prompts have opposite labels. We retained both pairs and the original denominator. This is a scoring replay. No new model inference was performed.

## Which parts of a score reproduce?

[Replay the actual predictions](https://fraware.github.io/model-claim-replay/replay.html) · [Rebuild the evidence](docs/REPLAY.md) · [Download v0.2.0](https://github.com/fraware/model-claim-replay/releases/tag/v0.2.0)

We retrained the classifier in a published [scikit-learn example](https://scikit-learn.org/1.8/auto_examples/classification/plot_digits_classification.html). It classified 871 of 899 digits correctly and matched every cell of the published confusion matrix. [Inspect the five threes classified as eights](https://fraware.github.io/model-claim-replay/replay.html#digits-38).

For the [GraphWalks campaign](https://fraware.github.io/model-claim-replay/replay.html#graphwalks), the evidence supports a narrower check. Replay seven disclosed answers and inspect why nine other selected tasks have no independently recomputed score. The Gemini and Claude investigations remain open.

## Run your first evidence replay

Install the alpha wheel with Python 3.10+ in a fresh virtual environment. The demo needs no API key, model calls or runtime dependencies.

```bash
python -m pip install https://github.com/fraware/model-claim-replay/releases/download/v0.2.0/model_claim_replay-0.2.0-py3-none-any.whl
claim-replay demo
```

Open `.runs/demo/report.html` in your browser. The three-task demo imports fixed responses, recomputes exact-match accuracy, and writes a self-contained HTML report and JSON evidence. Its **2/3 score is synthetic**.

The output directory must be new. For a second run use `claim-replay demo --out .runs/another-demo`.

## Real evidence

### Would the public GraphWalks prompts fit?

**100 of 200 prompts exceeded Gemini 4 Neon’s reported input limit of 1,048,576 tokens.** We counted each prompt in the pinned public [GraphWalks](https://huggingface.co/datasets/openai/graphwalks) BFS candidate set using Google’s token-count endpoint. This check generated no answers. Google’s evaluation cohort is unpublished, leaving its reported 95.2% F1 unresolved. [Inspect token counts by source ID](https://fraware.github.io/model-claim-replay/graphwalks.html#provider) or [check a bundle’s file digests](https://fraware.github.io/model-claim-replay/check.html).

| Experiment | Measured finding |
|---|---|
| [Gemini token counts](https://fraware.github.io/model-claim-replay/graphwalks.html#provider) | 100/200 public candidate inputs fit; 100/200 exceed the reported input limit. |
| [OpenAI campaign](docs/OPENAI_CAMPAIGN.md#observed-results) | 8/16 graded, 8 context-blocked; recorded mean F1 0.875 on graded tasks. |
| [GPT-6.2 Sol generation](https://fraware.github.io/model-claim-replay/graphwalks.html#openai-result) | One original task, F1 = 1.0; 255,598 input tokens, 572 output tokens. |
| [Deterministic BFS control](docs/GRAPHWALKS_CONTROL.md) | 200/200 tasks scored F1 = 1.0 using graph traversal, with zero model calls. |

[![GraphWalks candidate input-token ranges, measured with Gemini 4 Neon](website/graphwalks-input-feasibility.svg)](https://fraware.github.io/model-claim-replay/graphwalks.html)

The GPT-6.2 Sol result has an [original execution archive](evidence/graphwalks/openai-first-generation-2026-11-24/original-actions-artifact.zip) and [offline verification instructions](evidence/graphwalks/openai-first-generation-2026-11-24/README.md). Its disclosed final answer was rescored from the pinned reference. Full-answer extraction, provider execution and invoices are not independently authenticated. The separate [16-task campaign](docs/OPENAI_CAMPAIGN.md#observed-results) completed eight generations: seven disclosed scores were independently recomputed as F1 1.0; the recorded parser failure (F1 0) is withheld from rescoring. Eight longer tasks were blocked. [Original campaign archive](evidence/graphwalks/openai-campaign-paid-evidence-2026-11-24.zip). No score is reported for the entire 16-task cohort.

Recompute the disclosed scores offline from a repository checkout: `python -m pip install -e .` followed by `python scripts/verify_archived_evidence.py`. [Pinned source archive and verification scope](evidence/graphwalks/REFERENCE_INDEX.md).

**Neither the Gemini nor the Claude claim has been reproduced.** The candidate data, model and protocol are insufficient to claim replication of Google's 95.2% Gemini score. Neither OpenAI diagnostic estimates population accuracy.

## What you get

- **Claim manifests:** source URLs, reported metrics, declared conditions and reproduction blockers.
- **Local evidence bundles:** imported responses or explicit model runs, task coverage, SHA-256 commitments and standalone reports.
- **Official harness integration:** import Chartography Inspect AI logs, preserve the recorded scorer and compare compatible task/epoch pairs.
- **GraphWalks tooling:** pinned source audits, token feasibility, budget gates, offline F1 scoring and public-journal verification.

The CLI complements evaluation harnesses such as [Inspect AI](https://inspect.aisi.org.uk/). It focuses on the evidence linking a run to a named public claim.

## Choose your next step

| Goal | Guide |
|---|---|
| Run a local replay, import responses or compare Inspect logs | [Usage](docs/USAGE.md) |
| Inspect or reproduce a measured GraphWalks result | [GraphWalks dossier](docs/GRAPHWALKS.md) · [OpenAI campaign](docs/OPENAI_CAMPAIGN.md) |
| Check a local bundle in your browser | [Evidence checker](https://fraware.github.io/model-claim-replay/check.html) |
| Understand the trust boundary and scoring rules | [Methodology](docs/METHODOLOGY.md) |
| Investigate the registered Chartography claim | [Chartography dossier](docs/CHARTOGRAPHY.md) |
| Independently review the evidence or test onboarding | [Reviewer guide](docs/REVIEWER_GUIDE.md) |
| Add a claim, fix a bug or improve onboarding | [Contributing](CONTRIBUTING.md) |

## Development

```bash
git clone https://github.com/fraware/model-claim-replay.git
cd model-claim-replay
python -m pip install -e .
python -m unittest discover -s tests -v
```

See the [development guide](docs/DEVELOPMENT.md) for integration tests, website testing and automation scope. The project is pre-release; package installation currently uses GitHub. The [roadmap](docs/ROADMAP.md) separates implemented features from planned work.

MIT-licensed code. External benchmarks, models and evaluators retain their own licenses and access conditions. See [security and responsible disclosure](SECURITY.md).
