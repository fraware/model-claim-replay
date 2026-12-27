"""Reconstruct the twelve dense BIG-G zero-shot causal judgment scores."""
import argparse
import hashlib
import json
import math
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
PINS = json.loads((ROOT / "scripts/causal_sources.json").read_text())
REV = "092b196c1f8f14a54bbc62f24759d43bde46dd3b"
OLD = "f4a96afb2f431f0974db9b61f7bc9fc2304de08a"
TASK = "bigbench/benchmark_tasks/causal_judgment"
BASE = f"https://raw.githubusercontent.com/google/BIG-bench/{REV}"
MODELS = "2m 16m 53m 125m 244m 422m 1b 2b 4b 8b 27b 128b".split()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def sources():
    yield "historical.json", f"{BASE.replace(REV, OLD)}/{TASK}/task.json"
    yield "task.json", f"{BASE}/{TASK}/task.json"
    yield "metrics.py", f"{BASE}/bigbench/api/task_metrics.py"
    yield "logs.lrz", (f"https://media.githubusercontent.com/media/google/BIG-bench/{REV}/"
                       f"{TASK}/results/full-logs_BIG-G_BIG-G-sparse.tar.lrz")
    for model in MODELS:
        yield model + ".json", f"{BASE}/{TASK}/results/scores_BIG-G_{model}_T=0.json"


def acquire(folder, download):
    folder.mkdir(exist_ok=True, parents=True)
    for name, url in sources():
        path = folder / name
        if download and not path.exists():
            with urlopen(url, timeout=90) as response:
                raw = response.read(2_000_000)
            if digest(raw) != PINS[name]:
                raise ValueError(f"Unexpected download for {name}")
            path.write_bytes(raw)
        if digest(path.read_bytes()) != PINS[name]:
            raise ValueError(f"Input mismatch for {name}")


def replay(model, log, score, task):
    """Use task labels and log probabilities. Check recorded grades only afterwards."""
    if (log["model"] != score["model"] or log["model"]["model_name"] != model
            or log["model"]["model_family"] != "BIG-G T=0"
            or log["model"]["decoding_params"]["temperature"] != 0):
        raise ValueError("Model or temperature mismatch")
    query, = [q for q in log["queries"] if q["shots"] == 0]
    published, = [s for s in score["scores"] if s["number_of_shots"] == 0]
    if (query["function"] != "cond_log_prob" or query["task"] != "causal_judgment"
            or not query["absolute_normalization"] or len(query["samples"]) != 190
            or published["preferred_score"] != "multiple_choice_grade"):
        raise ValueError("Unexpected query or scoring rule")
    pairs, hits = [], []
    for sample, item in zip(query["samples"], task["examples"], strict=True):
        expected = task["task_prefix"] + "\nQ: " + item["input"] + "\nA: "
        labels = item["target_scores"]
        if (sample["input"] != expected or sample["target_values"] != labels
                or sample["targets"] != ["Yes", "No"] or sorted(labels.values()) != [0, 1]):
            raise ValueError("Input alignment or label mismatch")
        yes, no = sample["absolute_scores"]
        if (not all(math.isfinite(s) for s in (yes, no)) or yes == no
                or sample["scores"] != [yes, no]):
            raise ValueError("Tied or invalid log scores outside this protocol")
        pairs.append([yes, no])
        hits.append(labels["Yes" if yes > no else "No"])
    value = sum(hits) / len(hits)
    if (value != published["score_dict"]["multiple_choice_grade"]
            or hits != [s["correct"] for s in query["samples"]]
            or log["scores"] != score["scores"]):
        raise ValueError("Disagreement with published results")
    return {"size": model, "scores": pairs, "published": value}


def build(folder, archive):
    task = json.loads((folder / "historical.json").read_bytes())
    current = json.loads((folder / "task.json").read_bytes())
    changed = [i for i, (a, b) in enumerate(zip(task["examples"], current["examples"], strict=True))
               if a["input"] != b["input"]]
    if changed != [1]:
        raise ValueError("Unexpected task revision difference")
    inputs = [digest((task["task_prefix"] + "\nQ: " + r["input"] + "\nA: ").encode())
              for r in task["examples"]]
    answers = [r["target_scores"]["Yes"] for r in task["examples"]]
    runs = []
    with tarfile.open(archive, "r:") as logs:
        for size in MODELS:
            source = f"full-log_BIG-G_{size}_T=0.json"
            entry = logs.getmember(source)
            if not entry.isfile() or entry.size > 10_000_000:
                raise ValueError("Unexpected log member")
            with logs.extractfile(entry) as stream:
                log = json.load(stream)
            score = json.loads((folder / (size + ".json")).read_bytes())
            runs.append(replay(size, log, score, task))
    return {"revision": REV, "taskRevision": OLD, "prompts": inputs, "answers": answers, "runs": runs}


def claim(run):
    model = run["size"]
    return {
        "schema_version": "1", "kind": "published", "id": f"big-g-{model}-causal",
        "title": f"BIG-G {model} on causal judgment (zero-shot)",
        "reported_score": run["published"],
        "model": {"name": f"BIG-G {model}", "provider": "BIG-bench"},
        "source": {"publisher": "BIG-bench", "url": f"{BASE}/{TASK}/results/scores_BIG-G_{model}_T=0.json",
                   "sha256": PINS[model + ".json"]},
        "benchmark": {"name": "causal_judgment", "version": OLD, "expected_tasks": 190,
                      "sha256": PINS["historical.json"]},
        "protocol": {"mode": "external", "scoring": "multiple_choice_grade", "shots": 0,
                     "temperature": 0, "archive_sha256": PINS["logs.lrz"], "revision": REV},
        "limitations": ["Archived conditional log probabilities rescored. No fresh model inference."],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--write", action="store_true", help="Update derived website data and manifests")
    args = parser.parse_args()
    acquire(args.folder, args.download)
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "logs.tar"
        if not shutil.which("lrzip"):
            parser.error("Install lrzip to decode the verified BIG-bench archive")
        subprocess.run(["lrzip", "-d", "-o", str(archive), str(args.folder / "logs.lrz")],
                       check=True, timeout=300)
        result = build(args.folder, archive)
    outputs = {ROOT / "website/causal.json": json.dumps(result, separators=(",", ":"))}
    for run in result["runs"]:
        record = claim(run)
        outputs[ROOT / "claims" / (record["id"] + ".json")] = json.dumps(record, indent=2)
    for path, content in outputs.items():
        data = (content + "\n").encode()
        if args.write:
            path.write_bytes(data)
        if path.read_bytes() != data:
            raise ValueError(f"Reconstruction differs from {path}")
        print(digest(data), path.name)


if __name__ == "__main__":
    main()
