"""Cross-check every archived decision from the compact public evidence."""
import hashlib
import json
import unittest
from collections import Counter

from model_claim_replay.core import load_claim
from scripts.causal_replay import MODELS, ROOT, claim


class CausalReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (ROOT / "website/causal.json").read_bytes()
        cls.data = json.loads(raw)
        cls.digest = hashlib.sha256(raw).hexdigest()

    def test_manifest_and_grades(self):
        self.assertIn(self.digest, (ROOT / "website/causal.js").read_text())
        self.assertEqual([r["size"] for r in self.data["runs"]], MODELS)
        self.assertEqual(len(self.data["answers"]), 190)
        for run in self.data["runs"]:
            record = claim(run)
            self.assertEqual(load_claim(ROOT / "claims" / (record["id"] + ".json")), record)
            choices = []
            for yes, no in run["scores"]:
                self.assertNotEqual(yes, no)
                choices.append(int(yes > no))
            flags = [x == y for x, y in zip(choices, self.data["answers"], strict=True)]
            self.assertEqual(sum(flags) / 190, record["reported_score"])

    def test_tied_pair_and_conflicts(self):
        prompts = self.data["prompts"]
        self.assertEqual(Counter(Counter(prompts).values()), {1: 186, 2: 2})
        hits = {}
        for run in self.data["runs"]:
            for i, j in [(166, 167), (182, 184)]:
                self.assertEqual(prompts[i], prompts[j])
                self.assertNotEqual(self.data["answers"][i], self.data["answers"][j])
                self.assertEqual(run["scores"][i], run["scores"][j])
            hits[run["size"]] = {i for i, (yes, no) in enumerate(run["scores"])
                                 if (yes > no) == self.data["answers"][i]}
        a, b = hits["422m"], hits["2b"]
        self.assertEqual((len(a & b), len(a - b), len(b - a), 190 - len(a | b)), (38, 57, 57, 38))
