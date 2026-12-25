# What survives a replay?

[Inspect the 28 classifier errors](https://fraware.github.io/model-claim-replay/replay.html#digits-38) · [Inspect the 16 GraphWalks decisions](https://fraware.github.io/model-claim-replay/replay.html#graphwalks) · [Download the public report](../website/replay.json)

## Reproduction target

The [scikit-learn 1.8 example](https://scikit-learn.org/1.8/auto_examples/classification/plot_digits_classification.html) publishes a rounded accuracy of 0.97 and a 10 × 10 confusion matrix. Many predictions produce that accuracy. We transcribed the matrix into the [claim record](../claims/sklearn-digits-svc.json) and compare all cells with an exact integer check. Rows identify true digits and columns identify predictions.

We obtained 871/899 correct (96.89%). All 100 counts match. Of 91 test threes, 12 were missed, including five classified as eights. This is a fixed, ordered split. The result says nothing about a new population of writers. Identical counts do not identify the individual predictions in the original run.

## Rebuild from source

Use a fresh checkout of this revision on Linux with Python 3.12. The training extra pins NumPy, SciPy, scikit-learn, joblib and threadpoolctl. Installation needs package access. Training runs on CPU using the bundled digits data. No model service is called.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[reproduce]'
python scripts/reproduce_scores.py
claim-replay verify-public website/replay.json
```

The script verifies the ordered 1,797 × 64 integer feature bytes followed by all 1,797 labels encoded as unsigned bytes. It fits an RBF SVC with gamma 0.001 on rows 0 through 897, predicts rows 898 through 1796, verifies the matrix and reconstructs the separate campaign evidence. It rejects any difference in the final report bytes. A different implementation or numerical environment could disagree. Record the platform and package versions before investigating.

For an independent check, use the original example's split helper, compute a confusion matrix with labels 0 through 9 and compare to the publisher directly. Include the dataset digest and any differing cells in a [reproduction report](https://github.com/fraware/model-claim-replay/issues/new?template=developer-replay-feedback.yml). This is an internal reproduction. External confirmation is pending.

## What the archive establishes

The [GraphWalks campaign](OPENAI_CAMPAIGN.md) selected 16 tasks. All eight shorter tasks were graded. The eight longer tasks were context-blocked. The recorded mean of 0.875 is conditional on grading. The seven disclosed final lines each yield set F1 of 1. Both empty sets score 1 by convention. The eighth response failed parsing and its recorded zero is retained solely for reporting. Its raw answer is withheld. No score is assigned to the blocked group.

The [archive verifier](../scripts/verify_archived_evidence.py) checks historical bytes. The browser and the base CLI independently rescore the derived node lists and digit labels. They trust the release's pinned digest. A compromised distribution could replace both the bytes and checker. Compare against a separately obtained source revision. Provider execution, extraction, invoices and equivalence to a vendor claim are outside these checks.
