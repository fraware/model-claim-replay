"""Reproduce the published aggregates and reject altered public evidence."""
import io
import tempfile
from contextlib import redirect_stdout
import unittest
from pathlib import Path

from model_claim_replay.cli import main
from model_claim_replay.core import ReplayError
from model_claim_replay.public_replay import score_line, verify_report

REPORT = Path(__file__).resolve().parents[1] / "website/replay.json"


class PublicReplayTest(unittest.TestCase):
    def test_inspect_distinguishes_raw_dataset_from_text_tasks(self):
        manifest = REPORT.parents[1] / "claims/sklearn-digits-svc.json"
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["inspect", str(manifest)]), 0)
        self.assertIn("Raw feature and label digest", output.getvalue())
        self.assertNotIn("execution blocked", output.getvalue())

    def test_scopes(self):
        result = verify_report(REPORT)
        self.assertEqual((result["digits_correct"], result["digits_total"]), (871, 899))
        self.assertEqual((result["disclosed_rescored"], result["withheld"], result["blocked"]), (7, 1, 8))
        self.assertEqual(result["recorded_graded_mean"], 0.875)
        self.assertIsNone(result["full_cohort_mean"])

    def test_changed_bytes(self):
        with tempfile.TemporaryDirectory() as dest:
            changed = Path(dest) / "edited.json"
            changed.write_bytes(REPORT.read_bytes().replace(b'"recorded":0.0', b'"recorded":1.0'))
            with self.assertRaises(ReplayError):
                verify_report(changed)

    def test_empty_and_partial(self):
        self.assertEqual(score_line("Final Answer: []", []), 1)
        self.assertEqual(score_line("Final Answer: []", ["0000000000"]), 0)
        self.assertEqual(score_line("Final Answer: [0000000000]", ["0000000000", "1111111111"]), 2 / 3)
        with self.assertRaises(ReplayError):
            score_line("empty", [])
