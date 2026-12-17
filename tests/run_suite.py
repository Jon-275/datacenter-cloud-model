"""Run the full unittest inventory by module on a single CI runner."""

from __future__ import annotations

import io
import multiprocessing
import os
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import NamedTuple
from unittest.mock import patch


class Result(NamedTuple):
    """Keep worker success separate from inventory completeness."""

    ok: bool
    ids: list[str]
    log: str


def complete(expected: list[str], actual: list[str]) -> bool:
    """Reject empty discovery, duplicate IDs and incomplete or extra results."""
    return bool(expected) and len(expected) == len(set(expected)) and Counter(expected) == Counter(actual)


def cases(suite: unittest.TestSuite) -> Iterator[unittest.TestCase]:
    """Walk discovery results without dropping nested test classes."""
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


class Recorded(unittest.TextTestResult):
    """Report tests actually run, including individual skips."""

    def startTest(self, test: unittest.TestCase) -> None:
        """Record test identity before execution."""
        super().startTest(test)
        self.ids.append(test.id())

    def startTestRun(self) -> None:
        """Start a fresh inventory for this module."""
        self.ids: list[str] = []


def run_module(directory: Path, names: list[str]) -> Result:
    """Keep module and class fixtures together and isolate temporary files."""
    log = io.StringIO()
    with (
        tempfile.TemporaryDirectory() as scratch,
        patch.object(tempfile, "tempdir", scratch),
        patch.dict(os.environ, TMPDIR=scratch, TEMP=scratch, TMP=scratch),
        patch.object(sys, "path", [str(directory), *sys.path]),
    ):
        suite = unittest.TestLoader().loadTestsFromNames(names)
        result = unittest.TextTestRunner(stream=log, verbosity=2, resultclass=Recorded).run(suite)
    return Result(result.wasSuccessful(), result.ids, log.getvalue())


def execute(directory: Path, workers: int, *, progress: bool = False) -> Result:
    """Discover once and prioritize larger modules. Let worker crashes fail the job."""
    loader = unittest.TestLoader()
    with patch.object(sys, "path", [*sys.path]):
        suite = loader.discover(str(directory), pattern="test_*.py")
    if loader.errors:
        raise RuntimeError("\n".join(loader.errors))
    groups: dict[str, list[str]] = defaultdict(list)
    for case in cases(suite):
        groups[type(case).__module__].append(case.id())
    expected = [name for group in groups.values() for name in group]
    if not expected or len(expected) != len(set(expected)):
        raise ValueError("Empty or duplicate test inventory")
    actual: list[str] = []
    logs = []
    passed = True
    with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        jobs = [pool.submit(run_module, directory, names) for names in sorted(groups.values(), key=len, reverse=True)]
        for job in as_completed(jobs):
            result = job.result()
            if progress:
                print(f"Completed {len(actual) + len(result.ids)}/{len(expected)} tests", flush=True)
            actual.extend(result.ids)
            logs.append(result.log)
            passed &= result.ok
    if not complete(expected, actual):
        logs.append(f"Missing: {Counter(expected) - Counter(actual)}. Extra: {Counter(actual) - Counter(expected)}")
        passed = False
    return Result(passed, actual, "\n".join(logs))


if __name__ == "__main__":
    outcome = execute(Path(__file__).resolve().parent, workers=4, progress=True)
    print(outcome.log)
    print(f"Ran {len(outcome.ids)} tests across the full suite. Success: {outcome.ok}")
    raise SystemExit(0 if outcome.ok else 1)
