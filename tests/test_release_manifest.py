"""Exercise snapshot identity, promotion checks, and preservation of the previous site."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from build_site import SITE_SOURCES, build, build_from_source  # noqa: E402
from check_public_release import PAGES, PagesContentMismatch, verify_github, verify_pages, verify_release_downloads  # noqa: E402
from release_manifest import ARTIFACT_SOURCES, MANIFEST_NAME, WORKBOOK, git_blob, read_manifest, sha256_file  # noqa: E402
from verify_pages_deploy import DeploymentIdentity, verify_deployment  # noqa: E402

LEGACY_ACTIVATION_REVISION = "37a7ec9683d9cd9cdc2bccc06b2cd9f7c7a3ff87"


class ManifestTests(unittest.TestCase):
    """Verify the exact manifest contract and independent release checks."""

    def setUp(self) -> None:
        """Make a disposable checkout from a fixed release with the legacy templates."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.root = self.work / "repo"
        self.path = self.root / "site" / MANIFEST_NAME
        self.path.parent.mkdir(parents=True)
        self.payload = json.loads(git_blob(ROOT, LEGACY_ACTIVATION_REVISION, f"site/{MANIFEST_NAME}"))
        self.payload["platforms"] = {platform: {"status": "unverified"} for platform in self.payload["platforms"]}
        self.path.write_text(json.dumps(self.payload), encoding="utf-8")
        for relative in (*SITE_SOURCES, *ARTIFACT_SOURCES.values()):
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(git_blob(ROOT, self.payload["source_commit"], relative))

    def test_build_records_byte_identity_and_pins_guides(self) -> None:
        """Publish the manifest, every digest, and guides at the reviewed revision."""
        output = self.work / "output"
        build(output, root=self.root)
        guide = self.payload["guides_revision"]
        for file in ("index.html", "explorer.html"):
            text = (output / file).read_text(encoding="utf-8")
            self.assertIn(f"/blob/{guide}/docs/", text)
            self.assertNotIn("/blob/main/docs/", text)
        home = (output / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("are supported", home)
        for name in ("Excel for Mac", "Excel for Windows", "LibreOffice Calc"):
            self.assertIn(f"{name} is unverified.", home)
        self.assertEqual((output / "downloads" / MANIFEST_NAME).read_bytes(), self.path.read_bytes())
        lines = (output / "downloads" / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
        for relative, digest in self.payload["artifacts"].items():
            self.assertIn(f"{digest}  {Path(relative).name}", lines)

    def test_verified_mac_and_calc_preserve_unverified_windows(self) -> None:
        """Render mixed platform statuses for the same workbook."""
        evidence = {
            "status": "verified",
            "date": "2026-11-27",
            "evidence": "https://example.com/synthetic-test",
            "workbook_sha256": self.payload["artifacts"][WORKBOOK],
        }
        self.payload["platforms"].update(
            excel_macos={**evidence, "build": "16.115.2"},
            libreoffice_calc={**evidence, "build": "26.8.3.1"},
        )
        self.path.write_text(json.dumps(self.payload), encoding="utf-8")
        output = self.work / "verified"
        build(output, root=self.root)
        home = (output / "index.html").read_text(encoding="utf-8")
        self.assertIn("Excel for Mac is verified on 2026-11-27 (16.115.2).", home)
        self.assertIn("LibreOffice Calc is verified on 2026-11-27 (26.8.3.1).", home)
        self.assertIn("Excel for Windows is unverified.", home)

    def test_analyst_home_only_claims_mac_validation_when_verified(self) -> None:
        """Show the Mac validation result without displaying release or status details."""
        shutil.copyfile(ROOT / "site" / "index.html", self.root / "site" / "index.html")
        output = self.work / "analyst"
        build(output, root=self.root)
        home = output / "index.html"
        self.assertIn("Use desktop Excel with Automatic calculation.", home.read_text(encoding="utf-8"))
        self.assertNotIn("Validated on Mac", home.read_text(encoding="utf-8"))
        self.payload["platforms"]["excel_macos"] = {
            "status": "verified",
            "build": "16.115.3",
            "date": "2026-12-04",
            "evidence": "https://example.com/synthetic-test",
            "workbook_sha256": self.payload["artifacts"][WORKBOOK],
        }
        self.path.write_text(json.dumps(self.payload), encoding="utf-8")
        build(output, root=self.root)
        visible = home.read_text(encoding="utf-8")
        self.assertIn("Validated on Mac.", visible)
        for phrase in ("unverified", "Workbook v", "See release evidence", "16.115.3"):
            self.assertNotIn(phrase, visible)

    def test_invalid_or_stale_inputs_keep_previous_build(self) -> None:
        """Reject modified, missing, or unknowable inputs before site activation."""
        output = self.work / "output"
        build(output, root=self.root)
        old = (output / "downloads" / MANIFEST_NAME).read_bytes()
        for name in (
            "workbook/datacenter-neocloud-model.xlsx",
            "docs/examples/datacenter-ic-example.pdf",
            "docs/images/summary.png",
        ):
            path = self.root / name
            before = path.read_bytes()
            with self.subTest(path=name):
                path.write_bytes(before + b"extra")
                with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                    build(output, root=self.root, allow_missing_pdf=True)
                path.write_bytes(before)
                self.assertEqual((output / "downloads" / MANIFEST_NAME).read_bytes(), old)
        (self.root / "docs/images/summary.png").unlink()
        with self.assertRaises(FileNotFoundError):
            build(output, root=self.root)
        self.assertEqual((output / "downloads" / MANIFEST_NAME).read_bytes(), old)
        self.path.unlink()
        with self.assertRaises(FileNotFoundError):
            build(output, root=self.root)
        self.assertEqual((output / "downloads" / MANIFEST_NAME).read_bytes(), old)

    def test_manifest_rejects_ambiguous_and_unverified_claims(self) -> None:
        """Require a precise schema, immutable revisions, and matched dated evidence."""
        source = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read_manifest(source.replace(b'"schema_version": 1,', b'"schema_version": 1, "schema_version": 1,'))
        for field, replacement in (("schema_version", True), ("release_tag", "latest"), ("source_commit", "main")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                read_manifest(json.dumps({**self.payload, field: replacement}).encode())
        bad = {**self.payload["artifacts"], "../model.xlsx": "0" * 64}
        with self.assertRaisesRegex(ValueError, "artifact paths"):
            read_manifest(json.dumps({**self.payload, "artifacts": bad}).encode())
        platforms = {**self.payload["platforms"], "excel_windows": {"status": "verified", "build": "16.0"}}
        with self.assertRaisesRegex(ValueError, "platform evidence"):
            read_manifest(json.dumps({**self.payload, "platforms": platforms}).encode())
        platforms["excel_windows"].update(
            build="<16.0>",
            date="2026-11-27",
            evidence="https://example.com/synthetic-test",
            workbook_sha256=self.payload["artifacts"][WORKBOOK],
        )
        self.path.write_text(json.dumps({**self.payload, "platforms": platforms}), encoding="utf-8")
        build(self.work / "verified", root=self.root)
        home = (self.work / "verified/index.html").read_text(encoding="utf-8")
        self.assertIn("Excel for Windows is verified on 2026-11-27 (&lt;16.0&gt;).", home)
        self.assertIn("Excel for Mac is unverified.", home)
        platforms["excel_windows"]["workbook_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "platform evidence"):
            read_manifest(json.dumps({**self.payload, "platforms": platforms}).encode())

    def test_release_redownload_checks_resolved_commit_and_every_asset(self) -> None:
        """Reject a release whose tag, checksums or any published file differs."""
        output = self.work / "output"
        self.payload["release_tag"] = "v0.1.0"
        self.path.write_text(json.dumps(self.payload), encoding="utf-8")
        build(output, root=self.root)
        release = self.work / "release"
        release.mkdir()
        for relative in (*ARTIFACT_SOURCES, f"downloads/{MANIFEST_NAME}", "downloads/SHA256SUMS.txt"):
            path = output / relative
            shutil.copyfile(path, release / path.name)
        manifest = read_manifest(self.path.read_bytes())
        verify_release_downloads(output, release, manifest, manifest.source_commit)
        with self.assertRaisesRegex(ValueError, "source commit"):
            verify_release_downloads(output, release, manifest, "f" * 40)
        with self.assertRaisesRegex(ValueError, "unpublished"):
            no_tag = read_manifest(json.dumps({**self.payload, "release_tag": None}).encode())
            verify_release_downloads(output, release, no_tag, manifest.source_commit)
        (release / "summary.png").write_bytes(b"other image")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            verify_release_downloads(output, release, manifest, manifest.source_commit)

    def test_reject_inexact_github_asset_inventory(self) -> None:
        """Reject missing, extra, and duplicate attachments before starting downloads."""
        tag = "v0.1.0"
        manifest = read_manifest(json.dumps({**self.payload, "release_tag": tag}).encode())
        names = [*(Path(path).name for path in manifest.artifacts), MANIFEST_NAME, "SHA256SUMS.txt"]
        for inventory in (names[:-1], [*names, "unapproved.xlsx"], [*names, names[0]]):
            state = {"isDraft": False, "tagName": tag, "assets": [{"name": name} for name in inventory]}
            with self.subTest(inventory=inventory):
                with patch("check_public_release.subprocess.check_output", return_value=json.dumps(state)) as cli:
                    with self.assertRaisesRegex(ValueError, "asset inventory"):
                        verify_github(self.work, manifest)
                cli.assert_called_once()

    def test_source_pins_activation_and_rollback(self) -> None:
        """Candidate commits can be staged independently of the public site pointer."""
        for guide in (ROOT / "docs").glob("*.md"):
            shutil.copyfile(guide, self.root / "docs" / guide.name)

        def git(*args: str) -> str:
            """Run Git in the disposable fixture."""
            return subprocess.check_output(
                ["git", "-C", str(self.root), *args],
                text=True,
                timeout=10,
            ).strip()

        def commit(message: str) -> str:
            """Publish a local fixture revision without touching a remote."""
            git("add", ".")
            git("-c", "user.name=Fixture Maintainer", "-c", "user.email=fixtures@example.com", "commit", "-qm", message)
            return git("rev-parse", "HEAD")

        git("init", "-q")
        self.payload["source_commit"] = self.payload["guides_revision"] = commit("Approved snapshot")
        self.payload["platforms"]["excel_macos"] = {
            "status": "verified",
            "build": "16.115.3",
            "date": "2026-12-04",
            "evidence": f"{PAGES}/guides/model-guide.html#desktop-verification-v031",
            "workbook_sha256": self.payload["artifacts"][WORKBOOK],
        }
        active = self.path
        active.write_text(json.dumps(self.payload), encoding="utf-8")
        output = self.work / "output"
        build_from_source(output, active, root=self.root)
        prior_bytes = (output / "assets/summary.png").read_bytes()
        prior_home = (output / "index.html").read_bytes()
        prior_manifest = (output / "downloads" / MANIFEST_NAME).read_bytes()
        prior_checksum = (output / "downloads" / "SHA256SUMS.txt").read_bytes()
        prior_workbook = (output / WORKBOOK).read_bytes()

        home = self.root / "site/index.html"
        home.write_text(
            home.read_text(encoding="utf-8").replace("</main>", "<p>Copy proof</p></main>"), encoding="utf-8"
        )
        guide = self.root / "docs/getting-started.md"
        guide.write_text(guide.read_text(encoding="utf-8") + "\nGuide copy proof.\n", encoding="utf-8")
        copy_revision = commit("Reviewed website copy")
        pointer = active.with_name("content-revision.json")
        pointer_data = {
            "source_commit": self.payload["source_commit"],
            "manifest_sha256": sha256_file(active),
            "content_commit": copy_revision,
        }
        pointer.write_text(json.dumps(pointer_data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "outside reviewed history"):
            build_from_source(output, active, root=self.root, reviewed_ref=self.payload["source_commit"])
        with self.assertRaisesRegex(ValueError, "manifest digest"):
            pointer.write_text(json.dumps({**pointer_data, "manifest_sha256": "0" * 64}), encoding="utf-8")
            build_from_source(output, active, root=self.root, reviewed_ref=copy_revision)
        self.assertEqual((output / "index.html").read_bytes(), prior_home)
        pointer.write_text(json.dumps(pointer_data), encoding="utf-8")
        identity = DeploymentIdentity(copy_revision, 1, 1, 1, PAGES)
        receipt = self.work / "copy-receipt.json"
        with patch("verify_pages_deploy.verify_pages") as remote:
            with self.assertRaisesRegex(ValueError, "Staged site differs from the reviewed content"):
                verify_deployment(output, receipt, identity, root=self.root)
        remote.assert_not_called()
        build_from_source(output, active, root=self.root, reviewed_ref=copy_revision)
        self.assertIn(b"Copy proof", (output / "index.html").read_bytes())
        self.assertIn(b"Guide copy proof.", (output / "guides/getting-started.html").read_bytes())
        self.assertEqual((output / "downloads" / MANIFEST_NAME).read_bytes(), prior_manifest)
        self.assertEqual((output / "downloads" / "SHA256SUMS.txt").read_bytes(), prior_checksum)
        self.assertEqual((output / WORKBOOK).read_bytes(), prior_workbook)
        with patch("verify_pages_deploy.verify_pages"):
            verify_deployment(output, receipt, identity, root=self.root)
        self.assertEqual(json.loads(receipt.read_bytes())["site_revision"], copy_revision)

        evidence_guide = self.root / "docs/model-guide.md"
        full_guide = evidence_guide.read_text(encoding="utf-8")
        evidence_guide.write_text(
            full_guide.replace('id="desktop-verification-v031"', 'id="renamed"'), encoding="utf-8"
        )
        missing_evidence_revision = commit("Copy missing the existing evidence target")
        pointer.write_text(json.dumps({**pointer_data, "content_commit": missing_evidence_revision}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "missing fragment #desktop-verification-v031"):
            build_from_source(output, active, root=self.root, reviewed_ref=missing_evidence_revision)
        self.assertIn(b"Copy proof", (output / "index.html").read_bytes())
        evidence_guide.write_text(full_guide, encoding="utf-8")
        pointer.unlink()
        build_from_source(output, active, root=self.root)
        self.assertEqual((output / "index.html").read_bytes(), prior_home)

        candidate_preview = self.root / "docs/images/summary.png"
        candidate_preview.write_bytes(b"synthetic candidate preview")
        candidate_commit = commit("Candidate snapshot")
        build_from_source(output, active, root=self.root)
        self.assertEqual((output / "assets/summary.png").read_bytes(), prior_bytes)

        candidate = self.work / "candidate.json"
        payload = dict(self.payload)
        payload["source_commit"] = candidate_commit
        payload["artifacts"] = {**payload["artifacts"], "assets/summary.png": sha256_file(candidate_preview)}
        candidate.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "outside reviewed history"):
            build_from_source(output, candidate, root=self.root, reviewed_ref=self.payload["source_commit"])
        self.assertEqual((output / "assets/summary.png").read_bytes(), prior_bytes)
        build_from_source(output, candidate, root=self.root)
        self.assertEqual((output / "assets/summary.png").read_bytes(), candidate_preview.read_bytes())
        pointer.write_text(json.dumps(pointer_data), encoding="utf-8")
        active.write_bytes(candidate.read_bytes())
        build_from_source(output, active, root=self.root, reviewed_ref=candidate_commit)
        self.assertEqual((output / "assets/summary.png").read_bytes(), candidate_preview.read_bytes())
        self.assertNotIn(b"Guide copy proof.", (output / "guides/getting-started.html").read_bytes())
        with self.assertRaisesRegex(ValueError, "different release source"):
            build_from_source(output, active, root=self.root, reviewed_ref=candidate_commit, content_path=pointer)
        pointer.unlink()
        active.write_bytes(prior_manifest)
        build_from_source(output, active, root=self.root)
        self.assertEqual((output / "assets/summary.png").read_bytes(), prior_bytes)

        guide = self.root / "docs/model-guide.md"
        guide.write_text(
            guide.read_text(encoding="utf-8").replace("## Items to estimate separately", "## Renamed"), encoding="utf-8"
        )
        payload["guides_revision"] = commit("Guide without the pinned heading")
        candidate.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Missing pinned guide anchor"):
            build_from_source(output, candidate, root=self.root)
        self.assertEqual((output / "assets/summary.png").read_bytes(), prior_bytes)

        guide.write_text(
            "# Workbook guide\n\n"
            "## Items to estimate separately\n\n"
            "[Workbook](../workbook/datacenter-neocloud-model.xlsx?raw=1)\n",
            encoding="utf-8",
        )
        (self.root / ARTIFACT_SOURCES[WORKBOOK]).write_bytes(b"unapproved guide workbook")
        payload["guides_revision"] = commit("Guide points to candidate workbook bytes")
        candidate.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "links to different bytes"):
            build_from_source(output, candidate, root=self.root)
        self.assertEqual((output / "assets/summary.png").read_bytes(), prior_bytes)

    def test_candidate_serves_pinned_public_guides_and_preserves_rollback(self) -> None:
        """Verify guide inventories, external references, anonymous parity, and rollback."""
        for guide in (ROOT / "docs").glob("*.md"):
            shutil.copyfile(guide, self.root / "docs" / guide.name)
        git = ["git", "-C", str(self.root)]
        home = self.root / "site/index.html"
        guide_v1 = '<meta name="datacenter-public-guides" content="v1">'
        guide_v2 = '<meta name="datacenter-public-guides" content="v2">'
        guide_v3 = '<meta name="datacenter-public-guides" content="v3">'
        release_marker = "<!-- active-workbook-version -->"
        explorer = self.root / "site/explorer.html"

        def commit(message: str) -> str:
            """Write a revision to the disposable Git fixture."""
            subprocess.run([*git, "add", "."], check=True, timeout=10)
            subprocess.run(
                [
                    *git,
                    "-c",
                    "user.name=Fixture Maintainer",
                    "-c",
                    "user.email=fixtures@example.com",
                    "commit",
                    "-qm",
                    message,
                ],
                check=True,
                timeout=10,
            )
            return subprocess.check_output([*git, "rev-parse", "HEAD"], text=True, timeout=10).strip()

        for source in (home, explorer):
            source.write_text(
                source.read_text(encoding="utf-8")
                .replace(guide_v1, "")
                .replace(guide_v2, "")
                .replace(guide_v3, "")
                .replace(release_marker, ""),
                encoding="utf-8",
            )
        subprocess.run([*git, "init", "-q"], check=True, timeout=10)
        legacy = commit("Legacy source")
        output = self.work / "site"
        self.payload["source_commit"] = self.payload["guides_revision"] = legacy
        self.path.write_text(json.dumps(self.payload), encoding="utf-8")
        build_from_source(output, self.path, root=self.root)
        old_files = {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}

        home.write_text(
            home.read_text(encoding="utf-8").replace("<head>", f"<head>\n  {guide_v1}"),
            encoding="utf-8",
        )
        for source in (home, explorer):
            source.write_text(
                source.read_text(encoding="utf-8").replace("<body>", f"<body>\n  {release_marker}"), encoding="utf-8"
            )
        source = commit("Opt in to static guides")
        quick_start = self.root / "docs/getting-started.md"
        quick_start.write_text(
            quick_start.read_text(encoding="utf-8") + "\nPinned guide revision proof.\n", encoding="utf-8"
        )
        approved = commit("Approve guide revision")
        quick_start.write_text("# Pending guide\n", encoding="utf-8")

        candidate = self.work / "candidate.json"
        payload = {**self.payload, "source_commit": source, "guides_revision": approved, "release_tag": "v42.0.11"}
        candidate.write_text(json.dumps(payload), encoding="utf-8")
        build_from_source(output, candidate, root=self.root, reviewed_ref=approved)
        published = {
            "index.html",
            "getting-started.html",
            "glossary.html",
            "model-guide.html",
            "input-reference.html",
            "model-methods.html",
        }
        self.assertEqual({p.name for p in (output / "guides").iterdir()}, published)
        self.assertEqual((output / WORKBOOK).read_bytes(), old_files[Path(WORKBOOK)])
        for name in ("index.html", "explorer.html"):
            text = (output / name).read_text(encoding="utf-8")
            self.assertIn('href="guides/index.html"', text)
            self.assertNotIn("/blob/", text)
            self.assertIn('href="downloads/release-manifest.json">Workbook v42.0.11</a>', text)
            self.assertNotIn(release_marker, text)
        quick = (output / "guides/getting-started.html").read_text(encoding="utf-8")
        self.assertIn("Pinned guide revision proof.", quick)
        self.assertNotIn("Pending guide", quick)
        self.assertIn('href="../downloads/datacenter-neocloud-model.xlsx"', quick)
        self.assertNotIn("workbook-schedules.md#checks", quick)
        self.assertIn("Excel for Windows is unverified.", (output / "index.html").read_text(encoding="utf-8"))
        scope = (output / "guides/model-guide.html").read_text(encoding="utf-8")
        self.assertIn('id="items-to-estimate-separately"', scope)
        glossary = (output / "guides/glossary.html").read_text(encoding="utf-8")
        self.assertIn('id="acv"', glossary)
        self.assertIn('tabindex="0"', glossary)
        self.assertNotIn("workbook-schedules", glossary)

        def download(command: list[str], **_kwargs: object) -> None:
            """Serve staging bytes from a fake anonymous Pages endpoint."""
            self.assertIn("--disable", command)
            self.assertEqual(command[command.index("--proto") + 1], "=https")
            relative = command[-1].removeprefix(f"{PAGES}/") or "index.html"
            Path(command[command.index("--output") + 1]).write_bytes((output / relative).read_bytes())

        with patch("check_public_release.subprocess.run", side_effect=download) as curl:
            verify_pages(output, read_manifest(candidate.read_bytes()))
        urls = {call.args[0][-1] for call in curl.call_args_list}
        self.assertTrue({f"{PAGES}/guides/{name}" for name in published} <= urls)
        with (
            patch("check_public_release.monotonic", return_value=120),
            patch("check_public_release.subprocess.run") as curl,
        ):
            with self.assertRaisesRegex(TimeoutError, "deadline"):
                verify_pages(output, read_manifest(candidate.read_bytes()), deadline=120)
        curl.assert_not_called()

        home.write_text(
            home.read_text(encoding="utf-8")
            .replace(guide_v1, guide_v2)
            .replace(
                '<a href="#overview">Getting Started</a>',
                '<a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/getting-started.md">'
                "Getting Started</a>",
            ),
            encoding="utf-8",
        )
        v2_source = commit("Opt in to the public evidence pages")
        payload = {**payload, "source_commit": v2_source}
        candidate.write_text(json.dumps(payload), encoding="utf-8")
        build_from_source(output, candidate, root=self.root, reviewed_ref=v2_source)
        evidence_pages = {"workbook-schedules.html", "requirements-and-benchmarks.html"}
        self.assertEqual({p.name for p in (output / "guides").iterdir()}, published | evidence_pages)
        self.assertIn(
            '<a href="guides/getting-started.html">Getting Started</a>',
            (output / "index.html").read_text(encoding="utf-8"),
        )
        quick = (output / "guides/getting-started.html").read_text(encoding="utf-8")
        self.assertIn('href="workbook-schedules.html#checks"', quick)
        self.assertIn('href="../downloads/datacenter-neocloud-model.xlsx"', quick)
        self.assertIn('id="checks"', (output / "guides/workbook-schedules.html").read_text(encoding="utf-8"))
        self.assertIn(
            'href="workbook-schedules.html"',
            (output / "guides/model-guide.html").read_text(encoding="utf-8"),
        )
        self.assertIn(
            'href="requirements-and-benchmarks.html"',
            (output / "guides/index.html").read_text(encoding="utf-8"),
        )
        with patch("check_public_release.subprocess.run", side_effect=download) as curl:
            verify_pages(output, read_manifest(candidate.read_bytes()))
        urls = {call.args[0][-1] for call in curl.call_args_list}
        self.assertTrue({f"{PAGES}/guides/{name}" for name in evidence_pages} <= urls)

        candidate_pages = {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}
        home.write_text(home.read_text(encoding="utf-8").replace(guide_v2, guide_v3), encoding="utf-8")
        shutil.copyfile(ROOT / "site" / "explorer.html", explorer)
        v3_source = commit("Open detailed references on GitHub")
        github_payload = {**payload, "source_commit": v3_source}
        candidate.write_text(json.dumps(github_payload), encoding="utf-8")
        build_from_source(output, candidate, root=self.root, reviewed_ref=v3_source)
        self.assertEqual({p.name for p in (output / "guides").iterdir()}, published | evidence_pages)
        self.assertEqual((output / WORKBOOK).read_bytes(), old_files[Path(WORKBOOK)])
        github_docs = f"https://github.com/Jon-275/datacenter-cloud-model/blob/{approved}/docs/"
        for name, destinations in (
            (
                "guides/index.html",
                (
                    "workbook-schedules.md#find-the-right-schedule-by-question",
                    "model-methods.md#calculation-order",
                    "requirements-and-benchmarks.md#1-how-to-use-these-benchmarks",
                ),
            ),
            ("guides/getting-started.html", ("workbook-schedules.md#checks-how-to-audit-a-status-flag",)),
            (
                "explorer.html",
                (
                    "model-methods.md#token-throughput-pareto-speed-curves-and-joules-per-token",
                    "model-methods.md#calculation-order",
                ),
            ),
        ):
            text = (output / name).read_text(encoding="utf-8")
            for destination in destinations:
                self.assertIn(f'href="{github_docs}{destination}"', text)
        quick = (output / "guides/getting-started.html").read_text(encoding="utf-8")
        self.assertIn('href="../downloads/datacenter-neocloud-model.xlsx"', quick)
        self.assertIn('href="../downloads/datacenter-ic-example.pdf"', quick)
        self.assertIn('id="checks"', (output / "guides/workbook-schedules.html").read_text(encoding="utf-8"))
        self.assertIn('href="guides/getting-started.html"', (output / "index.html").read_text(encoding="utf-8"))

        github_pages = {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}
        quick_start.write_text("# Quick start\n\n[Evidence](workbook-schedules.md#missing-anchor)\n", encoding="utf-8")
        missing_github_anchor = commit("A GitHub guide link points to a missing section")
        candidate.write_text(json.dumps({**github_payload, "guides_revision": missing_github_anchor}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "missing GitHub guide fragment #missing-anchor"):
            build_from_source(output, candidate, root=self.root, reviewed_ref=missing_github_anchor)
        self.assertEqual(
            {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}, github_pages
        )

        candidate.write_text(json.dumps(payload), encoding="utf-8")
        build_from_source(output, candidate, root=self.root, reviewed_ref=v2_source)
        self.assertEqual(
            {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}, candidate_pages
        )

        candidate.write_text(json.dumps({**payload, "guides_revision": missing_github_anchor}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "missing fragment #missing-anchor"):
            build_from_source(output, candidate, root=self.root, reviewed_ref=missing_github_anchor)
        self.assertEqual(
            {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}, candidate_pages
        )

        quick_start.write_text(
            "# Quick start\n\n[Download the workbook][sample]\n\n"
            "[sample]: ../workbook/datacenter-neocloud-model.xlsx?raw=1\n",
            encoding="utf-8",
        )
        (self.root / ARTIFACT_SOURCES[WORKBOOK]).write_bytes(b"Unapproved workbook bytes")
        mismatched_revision = commit("A reference-style link names a different workbook")
        candidate.write_text(json.dumps({**payload, "guides_revision": mismatched_revision}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "links to different bytes for workbook"):
            build_from_source(output, candidate, root=self.root, reviewed_ref=mismatched_revision)
        self.assertEqual(
            {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}, candidate_pages
        )

        quick_start.write_text("# Quick start\n\n[Missing guide](future-guide.md)\n", encoding="utf-8")
        bad_revision = commit("A guide references an unpublished destination")
        candidate.write_text(json.dumps({**payload, "guides_revision": bad_revision}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unapproved local target"):
            build_from_source(output, candidate, root=self.root, reviewed_ref=bad_revision)
        self.assertEqual(
            {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}, candidate_pages
        )

        subprocess.run([*git, "switch", "--detach", v3_source], check=True, capture_output=True, timeout=10)
        guide_v4 = '<meta name="datacenter-public-guides" content="v4">'
        home.write_text(home.read_text(encoding="utf-8").replace(guide_v3, guide_v4), encoding="utf-8")
        quick_start.write_bytes(git_blob(self.root, approved, "docs/getting-started.md"))
        model_guide = self.root / "docs/model-guide.md"
        with model_guide.open("a", encoding="utf-8") as guide:
            guide.write("\n[Project README](../README.md)\n")
        walkthrough_source = commit("Keep only the full walkthrough on Pages")
        walkthrough_payload = {
            **github_payload,
            "source_commit": walkthrough_source,
            "guides_revision": walkthrough_source,
        }
        candidate.write_text(json.dumps(walkthrough_payload), encoding="utf-8")
        build_from_source(output, candidate, root=self.root, reviewed_ref=walkthrough_source)
        github_docs = f"https://github.com/Jon-275/datacenter-cloud-model/blob/{walkthrough_source}/docs/"
        for name in ("index.html", "explorer.html", "guides/getting-started.html"):
            text = (output / name).read_text(encoding="utf-8")
            self.assertIn(f'href="{github_docs}README.md"', text)
            self.assertNotIn('href="guides/index.html"', text)
        quick = (output / "guides/getting-started.html").read_text(encoding="utf-8")
        self.assertIn("Pinned guide revision proof.", quick)
        self.assertIn(f'href="{github_docs}model-guide.md"', quick)
        self.assertIn(f'href="{github_docs}workbook-schedules.md#checks-how-to-audit-a-status-flag"', quick)
        schedule = (output / "guides/workbook-schedules.html").read_text(encoding="utf-8")
        self.assertIn('id="checks"', schedule)
        self.assertIn(f'href="{github_docs}workbook-schedules.md#checks-how-to-audit-a-status-flag"', schedule)
        capacity = "power-where-do-megawatts-racks-and-floor-space-bottleneck"
        self.assertIn(f'id="capacity-{capacity}"', schedule)
        self.assertIn(f'href="{github_docs}workbook-schedules.md#capacity--{capacity}"', schedule)
        self.assertNotIn("<table", schedule)
        for guide, anchor in (("glossary", "acv"), ("model-guide", "desktop-verification-v031")):
            handoff = (output / f"guides/{guide}.html").read_text(encoding="utf-8")
            self.assertIn(f'id="{anchor}"', handoff)
            self.assertIn(f'href="{github_docs}{guide}.md#{anchor}"', handoff)
            self.assertNotIn("<table", handoff)
        for relative in (*ARTIFACT_SOURCES, "downloads/SHA256SUMS.txt"):
            self.assertEqual((output / relative).read_bytes(), github_pages[Path(relative)])
        with patch("check_public_release.subprocess.run", side_effect=download) as curl:
            verify_pages(output, read_manifest(candidate.read_bytes()))
        self.assertIn(f"{PAGES}/guides/workbook-schedules.html", {call.args[0][-1] for call in curl.call_args_list})

        build_from_source(output, self.path, root=self.root)
        self.assertEqual(
            {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()},
            old_files,
        )


class PagesDeploymentTests(unittest.TestCase):
    """Prove deployment receipt identities, convergence, and closed failures."""

    def setUp(self) -> None:
        """Create a lightweight staged manifest fixture for the retry tests."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.site = Path(temp.name)
        self.manifest = self.site / "downloads" / MANIFEST_NAME
        self.manifest.parent.mkdir()
        shutil.copyfile(ROOT / "site" / MANIFEST_NAME, self.manifest)
        self.receipt = self.site / "receipt.json"
        self.identity = DeploymentIdentity("e" * 40, 8421, 2, 3, f"{PAGES}/")

    def test_transient_drift_and_transport_retry_with_one_deadline(self) -> None:
        """Allow convergence, then record both deployed and approved manifest identities."""
        responses = [PagesContentMismatch("prior site"), subprocess.CalledProcessError(22, ["curl"]), None]
        with (
            patch("verify_pages_deploy.verify_pages", side_effect=responses) as probe,
            patch("verify_pages_deploy.sleep") as wait,
            patch("verify_pages_deploy.monotonic", return_value=25),
        ):
            verify_deployment(self.site, self.receipt, self.identity)
        self.assertEqual(probe.call_count, 3)
        self.assertEqual([call.args[0] for call in wait.call_args_list], [5, 10])
        self.assertEqual({call.kwargs["deadline"] for call in probe.call_args_list}, {145})
        saved = json.loads(self.receipt.read_text(encoding="utf-8"))
        manifest = read_manifest(self.manifest.read_bytes())
        self.assertEqual(saved["deployment_revision"], "e" * 40)
        self.assertEqual(saved["workflow_run_id"], 8421)
        self.assertEqual(saved["deployment_attempt"], 2)
        self.assertEqual(saved["verification_attempt"], 3)
        self.assertEqual(saved["manifest_sha256"], sha256_file(self.manifest))
        self.assertEqual(saved["source_commit"], manifest.source_commit)
        self.assertEqual(saved["guides_revision"], manifest.guides_revision)
        self.assertEqual(saved["release_tag"], manifest.release_tag)
        self.assertEqual(saved["checks"], 3)
        self.assertEqual(saved["status"], "verified")

    def test_persistent_or_terminal_failure_keeps_last_error(self) -> None:
        """Surface unresolved bytes and avoid retrying invalid inputs or credentials."""
        cases = (
            (PagesContentMismatch("unresolved byte drift"), 4, [5, 10, 20]),
            (ValueError("staged file does not match"), 1, []),
            (subprocess.CalledProcessError(60, ["curl"]), 1, []),
        )
        for issue, attempts, waits in cases:
            with (
                self.subTest(issue=issue),
                patch("verify_pages_deploy.verify_pages", side_effect=issue) as probe,
                patch("verify_pages_deploy.sleep") as wait,
            ):
                with self.assertRaises(type(issue)) as raised:
                    verify_deployment(self.site, self.receipt, self.identity)
                self.assertIs(raised.exception, issue)
                self.assertEqual(probe.call_count, attempts)
                self.assertEqual([call.args[0] for call in wait.call_args_list], waits)
                saved = json.loads(self.receipt.read_text(encoding="utf-8"))
                self.assertEqual(saved["checks"], attempts)
                self.assertEqual(saved["status"], "failed")
                self.assertEqual(saved["error"], str(issue))

    def test_wrong_public_url_fails_before_any_remote_read(self) -> None:
        """Keep even a misconfigured deployment within the fixed Pages origin."""
        wrong = DeploymentIdentity("e" * 40, 8421, 2, 3, "https://elsewhere.invalid/")
        with patch("verify_pages_deploy.verify_pages") as probe:
            with self.assertRaisesRegex(ValueError, "deployment URL"):
                verify_deployment(self.site, self.receipt, wrong)
        probe.assert_not_called()

    def test_retry_delay_cannot_extend_verification_deadline(self) -> None:
        """Keep the final observed failure when the budget cannot fit another retry."""
        issue = PagesContentMismatch("last observed file disagrees")
        with (
            patch("verify_pages_deploy.verify_pages", side_effect=issue) as probe,
            patch("verify_pages_deploy.sleep") as wait,
            patch("verify_pages_deploy.monotonic", side_effect=[25, 143]),
        ):
            with self.assertRaises(PagesContentMismatch) as raised:
                verify_deployment(self.site, self.receipt, self.identity)
        self.assertIs(raised.exception, issue)
        probe.assert_called_once()
        wait.assert_not_called()
        self.assertEqual(json.loads(self.receipt.read_text(encoding="utf-8"))["status"], "failed")


if __name__ == "__main__":
    unittest.main()
