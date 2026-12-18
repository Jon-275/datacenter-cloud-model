"""Check the historical records independently of the active public guides."""

from hashlib import sha256
from pathlib import Path
from posixpath import dirname, join, normpath
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from public_guides import _markdown_source_links, _public_link, guide_routes, render_public_guides  # noqa: E402
from release_manifest import ARTIFACT_SOURCES, markdown_anchors  # noqa: E402

ARCHIVE = ROOT / "archive"
REVISION = "aca0644ea23e7a4b18427758a5e18ed09e2d5e37"
INVENTORY_SHA256 = "d0c58a3c41332a8d776d2c0aaa444d712fd317b7c5aa5f97796ff5fa8100825f"


class HistoricalArchiveTests(unittest.TestCase):
    """Keep archived evidence recoverable without coupling current instructions to old releases."""

    def test_restore_and_reconcile(self) -> None:
        """Restore the exact inventory even in a source export with no Git objects."""
        sums = (ARCHIVE / "SHA256SUMS.txt").read_bytes()
        self.assertEqual(sha256(sums).hexdigest(), INVENTORY_SHA256)
        records = dict(line.split("  ") for line in sums.decode().splitlines())
        index = (ARCHIVE / "README.md").read_text()
        self.assertIn(REVISION, index)
        self.assertEqual(
            {p.relative_to(ARCHIVE).as_posix() for p in ARCHIVE.rglob("*") if p.is_file()},
            {"README.md", "SHA256SUMS.txt"} | {name + ".txt" for name in records.values()},
        )
        with tempfile.TemporaryDirectory() as tmp:
            for digest, name in records.items():
                self.assertIn(name, index)
                self.assertFalse((ROOT / name).exists())
                restored = Path(tmp, name)
                restored.parent.mkdir(parents=True, exist_ok=True)
                original = ARCHIVE / (name + ".txt")
                self.assertFalse(original.is_symlink())
                shutil.copyfile(original, restored)
                self.assertEqual(sha256(restored.read_bytes()).hexdigest(), digest)

    def test_historical_links(self) -> None:
        """Resolve historical relative paths and bookmarks in their original revision."""
        if not shutil.which("git") or not (ROOT / ".git").exists():
            self.skipTest("Source export. The independent archive digest check still runs.")
        if subprocess.run(["git", "cat-file", "-e", REVISION], cwd=ROOT, capture_output=True).returncode:
            self.skipTest("Historical revision unavailable. The independent archive digest check still runs.")

        def blob(name: str) -> bytes:
            """Read a committed file without changing the checkout."""
            return subprocess.check_output(["git", "show", f"{REVISION}:{name}"], cwd=ROOT)

        for path in ARCHIVE.rglob("*.md.txt"):
            name = path.relative_to(ARCHIVE).with_suffix("").as_posix()
            self.assertEqual(path.read_bytes(), blob(name))
            for href in _markdown_source_links(path.read_text()):
                link = urlsplit(href)
                if link.scheme or link.netloc:
                    continue
                target = normpath(join(dirname(name), link.path)) if link.path else name
                data = blob(target)
                if link.fragment:
                    self.assertIn(link.fragment, markdown_anchors(data.decode()))

    def test_archive_stays_out_of_guides_and_downloads(self) -> None:
        """Reject accidental archive routes while preserving old desktop bookmarks."""
        routes = guide_routes("v4")
        for path in (*routes, *routes.values(), *ARTIFACT_SOURCES.values()):
            self.assertNotIn("archive", Path(path).parts)
        old = "development/desktop-verification.md"
        self.assertEqual(
            _public_link(old + "#release-v021-desktop-qualification", routes, {}), "../index.html#compatibility"
        )
        self.assertIn('id="compatibility"', (ROOT / "site/index.html").read_text())
        archive = "../archive/docs/development/desktop-verification.md.txt"
        with self.assertRaisesRegex(ValueError, "Unapproved"):
            render_public_guides({archive: "# Ledger"}, {archive: "guides/ledger.html"})
        for path in (ROOT / "README.md", *(ROOT / "docs").glob("*.md"), *(ROOT / "site").glob("*.html")):
            self.assertNotIn(old, path.read_text())
            self.assertNotIn("/archive/docs/development/", path.read_text())
        operations = (ROOT / "docs/development/enterprise-operations.md").read_text()
        self.assertIn("v060-verification.md#desktop-checks", operations)
        self.assertNotIn("desktop-verification.md", operations)
        config = tomllib.loads((ROOT / "devloop.toml").read_text())
        for scope in (config["tiers"]["1"], config["review"]["files"]):
            self.assertIn("docs/development/*-verification.md", scope)
            self.assertIn("archive/*", scope)
