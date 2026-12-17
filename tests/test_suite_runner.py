"""A parallel CI run must have the same tests and failure semantics as serial discovery."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import run_suite


class SuiteRunnerTests(unittest.TestCase):
    def test_discovery_and_failure(self) -> None:
        """Run nested classes, a skip and a deliberate failure through real workers."""
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture = "import unittest\nclass Cases(unittest.TestCase):\n    def test_case(self):\n        "
            (root / "test_one.py").write_text(fixture + "self.skipTest('expected skip')\n")
            (root / "test_two.py").write_text(fixture + "self.fail('expected failure')\n")
            result = run_suite.execute(root, workers=2)
            self.assertFalse(result.ok)
            self.assertEqual(sorted(result.ids), ["test_one.Cases.test_case", "test_two.Cases.test_case"])
            self.assertIn("expected failure", result.log)
            self.assertIn("expected skip", result.log)

    def test_discovery_error(self) -> None:
        """Surface import failures before workers start."""
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "test_broken.py").write_text("raise ImportError('broken fixture')\n")
            with self.assertRaisesRegex(RuntimeError, "broken fixture"):
                run_suite.execute(root, workers=1)

    def test_missing_or_duplicate(self) -> None:
        """A worker cannot compensate for a missing case by running another twice."""
        for ids in ([], ["a"], ["a", "a"], ["a", "b", "b"], ["a", "c"]):
            with self.subTest(ids=ids):
                self.assertFalse(run_suite.complete(["a", "b"], ids))
        self.assertFalse(run_suite.complete([], []))
        self.assertFalse(run_suite.complete(["a", "a"], ["a", "a"]))
        self.assertTrue(run_suite.complete(["a", "b"], ["b", "a"]))
