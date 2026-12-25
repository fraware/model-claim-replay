"""Refit the published classifier and rebuild the disclosed LLM scoring evidence."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

from verify_archived_evidence import EVIDENCE, INDEX_NAME, ROOT, verify_archived_evidence

CLAIM = ROOT / "claims/sklearn-digits-svc.json"
REPORT = ROOT / "website/replay.json"


def digits():
    """Use contiguous slices independently of the publisher's split helper."""
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.svm import SVC

    claim = json.loads(CLAIM.read_bytes())
    if sklearn.__version__ != "1.8.0":
        raise ValueError("Install scikit-learn==1.8.0")
    x, y = load_digits(return_X_y=True)
    raw = b""
    for array in (x, y):
        packed = array.astype("uint8")
        if not np.array_equal(array, packed):
            raise ValueError("Non-byte dataset values")
        raw += packed.tobytes()
    digest = hashlib.sha256(raw).hexdigest()
    if x.shape != (1797, 64) or digest != claim["benchmark"]["raw_uint8_features_then_labels_sha256"]:
        raise ValueError("Unexpected digits dataset or order")
    protocol = claim["protocol"]
    if protocol["train"] != [0, 898] or protocol["test"] != [898, 1797]:
        raise ValueError("Unexpected split")
    predicted = SVC(gamma=0.001).fit(x[:898], y[:898]).predict(x[898:])
    matrix = np.zeros((10, 10), dtype=int)
    np.add.at(matrix, (y[898:], predicted), 1)
    if (matrix.tolist() != protocol["reference_confusion_matrix"]
            or round(float(matrix.trace() / matrix.sum()), 2) != claim["reported_score"]):
        raise ValueError("Published result mismatch")
    return {"source": claim["source"]["url"], "dataset_sha256": digest,
            "truth": y[898:].tolist(), "predictions": predicted.tolist(),
            "published": protocol["reference_confusion_matrix"]}


def graphwalks():
    """Retain every selected ID, including withheld and blocked observations."""
    verify_archived_evidence()
    with zipfile.ZipFile(EVIDENCE / "verified-bfs-reference-index.zip") as archive:
        refs = {r["id"]: r for r in map(json.loads, archive.read(INDEX_NAME).splitlines())}
    rows = []
    with zipfile.ZipFile(EVIDENCE / "openai-campaign-paid-evidence-2026-11-24.zip") as archive:
        for i in range(1, 17):
            outcome = json.loads(archive.read(f"task-{i:02d}-outcome.json"))
            row = {"id": outcome["id"], "status": outcome["status"]}
            if row["status"] == "graded":
                row["recorded"] = outcome["grade"]["f1"]
                if "final_line" in outcome:
                    row.update(line=outcome["final_line"], reference=refs[row["id"]]["answer_nodes"])
            rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Regenerate pinned website evidence")
    args = parser.parse_args()
    report = {"schema": "claim-replay/1", "digits": digits(), "campaign": graphwalks()}
    data = (json.dumps(report, separators=(",", ":"), sort_keys=True) + "\n").encode()
    if args.write:
        REPORT.write_bytes(data)
    if REPORT.read_bytes() != data:
        raise ValueError("Replay diverges from committed evidence")
    print(hashlib.sha256(data).hexdigest(), REPORT.name)


if __name__ == "__main__":
    main()
