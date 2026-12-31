import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

import checker  # noqa: E402

REGISTRY = checker.load_registry(ROOT / "registry.csv")


def write_tmp(obj):
    fh = tempfile.NamedTemporaryFile(
        "w", suffix=".json", delete=False, encoding="utf-8"
    )
    json.dump(obj, fh)
    fh.close()
    return fh.name


class TestExamples(unittest.TestCase):
    def test_lower_example_approved(self):
        status, msg = checker.check_submission(
            ROOT / "examples" / "lower-bound-fano-7x7.json", REGISTRY
        )
        self.assertEqual(status, "APPROVED", msg)
        self.assertIn("sha256=", msg)

    def test_deletion_example_approved(self):
        status, msg = checker.check_submission(
            ROOT / "examples" / "upper-bound-deletion-17x19.json", REGISTRY
        )
        self.assertEqual(status, "APPROVED", msg)
        self.assertIn("150", msg)


class TestInvalid(unittest.TestCase):
    def test_matrix_with_3x3_rejected(self):
        # First three rows share columns 0,1,2 -> forbidden.
        sub = {
            "kind": "lower_bound", "m": 3, "n": 3, "value": 9,
            "author": "test", "date": "2026-12-31",
            "matrix": ["111", "111", "111"],
        }
        status, msg = checker.check_submission(write_tmp(sub), REGISTRY)
        self.assertEqual(status, "REJECTED")
        self.assertIn("3x3", msg)

    def test_wrong_ones_count_rejected(self):
        sub = {
            "kind": "lower_bound", "m": 2, "n": 2, "value": 99,
            "author": "test", "date": "2026-12-31",
            "matrix": ["10", "01"],
        }
        status, _ = checker.check_submission(write_tmp(sub), REGISTRY)
        self.assertEqual(status, "REJECTED")

    def test_deletion_too_strong_rejected(self):
        # floor(19*143/18)=150, claiming 149 by deletion is unjustified.
        sub = {
            "kind": "upper_bound", "m": 17, "n": 19, "value": 149,
            "author": "test", "date": "2026-12-31",
            "certificate": {
                "type": "deletion",
                "base": {"m": 17, "n": 18, "value": 143},
            },
        }
        status, msg = checker.check_submission(write_tmp(sub), REGISTRY)
        self.assertEqual(status, "REJECTED")
        self.assertIn("150", msg)

    def test_deletion_unknown_base_rejected(self):
        sub = {
            "kind": "upper_bound", "m": 30, "n": 31, "value": 999,
            "author": "test", "date": "2026-12-31",
            "certificate": {
                "type": "deletion",
                "base": {"m": 30, "n": 30, "value": 900},
            },
        }
        status, _ = checker.check_submission(write_tmp(sub), REGISTRY)
        self.assertEqual(status, "REJECTED")

    def test_exhaustive_search_is_claimed(self):
        sub = {
            "kind": "upper_bound", "m": 11, "n": 26, "value": 133,
            "author": "test", "date": "2026-12-31",
            "certificate": {
                "type": "exhaustive_search",
                "code": "https://example.invalid/repo@abc",
                "log": "https://example.invalid/log",
            },
        }
        status, _ = checker.check_submission(write_tmp(sub), REGISTRY)
        self.assertEqual(status, "CLAIMED")


if __name__ == "__main__":
    unittest.main()
