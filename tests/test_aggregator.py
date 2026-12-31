import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

import build_table  # noqa: E402


class TestAggregator(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.subs = self.tmp / "submissions"
        self.subs.mkdir()
        self.registry = ROOT / "registry.csv"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_accepted_example_submission_appears_in_table(self):
        # The Fano 7x7 example, as if merged via PR into submissions/.
        shutil.copy(
            ROOT / "examples" / "lower-bound-fano-7x7.json",
            self.subs / "lower-7x7-21-example.json",
        )
        rows = build_table.load_registry_rows(self.registry)
        self.assertNotIn((7, 7), rows)
        accepted = build_table.merge_submissions(
            rows, self.subs, self.registry
        )
        self.assertEqual(len(accepted), 1)
        self.assertEqual(accepted[0]["status"], "APPROVED")
        # New cell created from the submission, lower bound 21, automatic.
        self.assertEqual(rows[(7, 7)]["lower"], "21")
        self.assertEqual(rows[(7, 7)]["level"], "automatic")
        page = build_table.render(rows, accepted)
        self.assertIn("z(7,7)", page)
        self.assertIn("21", page)
        self.assertIn("lower-7x7-21-example.json", page)

    def test_submission_improving_existing_cell(self):
        # Deletion example: z(17,19) <= 150, equal to registry, so the
        # bound does not change but the submission is listed.
        shutil.copy(
            ROOT / "examples" / "upper-bound-deletion-17x19.json",
            self.subs / "upper-17x19-150-example.json",
        )
        rows = build_table.load_registry_rows(self.registry)
        accepted = build_table.merge_submissions(
            rows, self.subs, self.registry
        )
        self.assertEqual(len(accepted), 1)
        self.assertEqual(rows[(17, 19)]["upper"], "150")
        self.assertEqual(rows[(17, 19)]["status"], "exact")
        page = build_table.render(rows, accepted)
        self.assertIn("upper-17x19-150-example.json", page)

    def test_rejected_submission_is_skipped(self):
        (self.subs / "bad.json").write_text(
            '{"kind":"lower_bound","m":3,"n":3,"value":9,'
            '"author":"test","date":"2026-12-31",'
            '"matrix":["111","111","111"]}',
            encoding="utf-8",
        )
        rows = build_table.load_registry_rows(self.registry)
        accepted = build_table.merge_submissions(
            rows, self.subs, self.registry
        )
        self.assertEqual(accepted, [])
        self.assertNotIn((3, 3), rows)


if __name__ == "__main__":
    unittest.main()
