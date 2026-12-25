"""Verify exact public report bytes and recompute scores using only Python."""
import hashlib
import json
import re
from pathlib import Path

from .core import ReplayError

DIGEST = "f2288ebae07f7e567d5ea9fc1f08911ab01a047e1866791422201d61aec703a8"


def score_line(line: str, reference: list[str]) -> float:
    """Parse only the canonical disclosed node-list format of this campaign."""
    if not re.fullmatch(r"Final Answer: \[(?:[0-9a-f]{10}(?:, [0-9a-f]{10})*)?\]", line):
        raise ReplayError("Unexpected disclosed answer format")
    nodes = set(re.findall(r"[0-9a-f]{10}", line))
    expected = set(reference)
    size = len(nodes) + len(expected)
    return 2 * len(nodes & expected) / size if size else 1.0


def verify_report(path: Path) -> dict:
    """Reject alternate bytes before parsing, including edited outcome subsets."""
    with path.open("rb") as stream:
        raw = stream.read(100_001)
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ReplayError("Report differs from the v0.2.0 public evidence")
    report = json.loads(raw)
    digits = report["digits"]
    matrix = [[0] * 10 for _ in range(10)]
    for truth, predicted in zip(digits["truth"], digits["predictions"], strict=True):
        matrix[truth][predicted] += 1
    if matrix != digits["published"]:
        raise ReplayError("Confusion matrix mismatch")
    rows = report["campaign"]
    disclosed = [r for r in rows if "line" in r]
    for row in disclosed:
        if score_line(row["line"], row["reference"]) != row["recorded"]:
            raise ReplayError(f"F1 mismatch for {row['id']}")
    graded = [r["recorded"] for r in rows if r["status"] == "graded"]
    return {"sha256": DIGEST, "digits_correct": sum(matrix[i][i] for i in range(10)),
            "digits_total": len(digits["truth"]), "matrix_matches": True,
            "campaign_selected": len(rows), "graded": len(graded),
            "disclosed_rescored": len(disclosed), "withheld": len(graded) - len(disclosed),
            "blocked": len(rows) - len(graded), "recorded_graded_mean": sum(graded) / len(graded),
            "full_cohort_mean": None, "provider_authenticated": False}
