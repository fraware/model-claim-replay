# Which parts of a benchmark score reproduce?

[Explore the evidence](https://fraware.github.io/model-claim-replay/replay.html) · [Methods](https://github.com/fraware/model-claim-replay/blob/v0.2.0/docs/REPLAY.md)

We reproduced the published scikit-learn handwritten-digit classifier result by retraining from the ordered data. All 100 confusion matrix cells matched. Inspect each of the 28 mistakes in our run.

The [GraphWalks replay](https://fraware.github.io/model-claim-replay/replay.html#graphwalks) shows a different level of evidence. Of 16 selected tasks, eight were graded and seven answers were disclosed. Rescore those seven locally. The recorded 0.875 applies to the eight graded tasks only. No vendor LLM claim has been reproduced.

Download the wheel and replay.json into a fresh environment with Python 3.10+ and check SHA256SUMS. Then run

```bash
python -m pip install --no-deps ./model_claim_replay-0.2.0-py3-none-any.whl
claim-replay verify-public replay.json
```

This alpha accepts the exact report shipped here. Use the source archive and Python 3.12 for full retraining. Please [report discrepancies](https://github.com/fraware/model-claim-replay/issues/new?template=developer-replay-feedback.yml) with the revision and the first differing cell.
