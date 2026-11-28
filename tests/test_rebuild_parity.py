"""Verify that the release gate compares tracked and independently rebuilt files."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from release_manifest import ARTIFACT_SOURCES  # noqa: E402


class RebuildParityTests(unittest.TestCase):
    """Run the same artifact verification command used by CI."""

    def setUp(self) -> None:
        """Copy the synthetic release artifacts into three isolated locations."""
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name)
        self.tracked, self.first, self.second = (base / name for name in ("tracked", "first", "second"))
        for folder in (self.tracked, self.first, self.second):
            for relative in ARTIFACT_SOURCES.values():
                if relative == "LICENSE":
                    continue
                target = folder / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, target)

    def verify(self) -> subprocess.CompletedProcess[str]:
        """Return the status and diagnostics from the release gate."""
        return subprocess.run(
            [
                sys.executable,
                str(ROOT / "tools/check_rebuild_parity.py"),
                self.first,
                self.second,
                "--tracked",
                self.tracked,
            ],
            text=True,
            capture_output=True,
            timeout=15,
        )

    def test_matching_release_set_passes(self) -> None:
        """Every approved generated artifact may pass with matching rebuilds."""
        result = self.verify()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("7 generated release artifacts", result.stdout)

    def test_same_dimensions_wrong_preview_is_rejected(self) -> None:
        """A valid same-size image fails even when both independent builds agree."""
        preview = self.tracked / "docs/images/summary.png"
        with Image.open(preview) as original:
            dimensions = original.size
        Image.new("RGB", dimensions, "white").save(preview)
        with Image.open(preview) as wrong_preview:
            self.assertEqual(wrong_preview.size, dimensions)
            self.assertEqual(wrong_preview.format, "PNG")

        result = self.verify()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Tracked artifact differs from rebuild: docs/images/summary.png", result.stderr)

    def test_rebuild_difference_and_missing_artifact_are_rejected(self) -> None:
        """Require both rebuilt bundles to match and report missing files."""
        (self.second / "docs/examples/datacenter-ic-example.pdf").write_bytes(b"other report")
        (self.first / "docs/images/social-preview.png").unlink()
        result = self.verify()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Rebuilds differ: docs/examples/datacenter-ic-example.pdf", result.stderr)
        self.assertIn("Missing first rebuild artifact: docs/images/social-preview.png", result.stderr)


if __name__ == "__main__":
    unittest.main()
