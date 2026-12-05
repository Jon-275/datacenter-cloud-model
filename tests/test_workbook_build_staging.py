"""Exercise the workbook compiler when writers overlap and validation fails."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from stat import S_IMODE
import sys
from tempfile import TemporaryDirectory
from threading import Barrier, Lock
import unittest
from unittest.mock import patch

from openpyxl import Workbook, load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from build_workbook import build_model_workbook  # noqa: E402


class WorkbookBuildStagingTests(unittest.TestCase):
    """Validate the destination and staging ownership after overlapping builds."""

    def test_competing_builds_keep_separate_staging_paths(self) -> None:
        """Both workers finish, and the destination contains a complete workbook."""
        writers = Barrier(2, timeout=15)
        save_lock = Lock()
        original_save = Workbook.save
        staging_paths: list[Path] = []

        def synchronized_save(workbook: Workbook, path: Path) -> None:
            """Let both workers reach layout and verification after saving."""
            with save_lock:
                staging_paths.append(path)
                original_save(workbook, path)
            writers.wait()

        with TemporaryDirectory() as temp:
            location = Path(temp)
            final = location / "model.xlsx"
            with patch.object(Workbook, "save", synchronized_save), ThreadPoolExecutor(2) as pool:
                results = [pool.submit(build_model_workbook, final) for _ in range(2)]
                for result in results:
                    # The test measures file ownership and integrity while the writers compete.
                    self.assertGreater(len(result.result(timeout=60)), 10_000)
            self.assertEqual(len(set(staging_paths)), 2)
            self.assertEqual(list(location.iterdir()), [final])
            ordinary = location / "ordinary"
            ordinary.touch()
            self.assertEqual(S_IMODE(final.stat().st_mode), S_IMODE(ordinary.stat().st_mode))
            workbook = load_workbook(final, data_only=True, read_only=True)
            try:
                self.assertEqual(len(workbook.sheetnames), 17)
                self.assertEqual(workbook["Checks"]["D18"].value, "PASS")
            finally:
                workbook.close()

    def test_validation_failure_preserves_previous_destination(self) -> None:
        """A failed staging candidate leaves the prior file and no temporary state."""
        with TemporaryDirectory() as temp:
            location = Path(temp)
            final = location / "model.xlsx"
            final.write_bytes(b"previous workbook")
            with patch("build_workbook.evaluate_and_inject_cached_values", side_effect=ValueError("invalid formula")):
                with self.assertRaisesRegex(ValueError, "invalid formula"):
                    build_model_workbook(final)
            self.assertEqual(final.read_bytes(), b"previous workbook")
            self.assertEqual(list(location.iterdir()), [final])
