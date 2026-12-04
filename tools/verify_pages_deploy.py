"""Verify an exact Pages deployment anonymously and write its verification receipt."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from filecmp import cmp
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from build_site import ROOT, build_from_source
from check_public_release import MANIFEST_PATH, PAGES, PagesContentMismatch, verify_pages
from release_manifest import (
    CONTENT_NAME,
    MANIFEST_NAME,
    WORKBOOK,
    ContentRevision,
    read_content_revision,
    read_manifest,
)

RETRY_DELAYS = (5, 10, 20)
VERIFICATION_SECONDS = 120
# DNS, connection, transfer, HTTP, timeout, empty response, or older larger file.
RETRYABLE_CURL_EXITS = frozenset({6, 7, 18, 22, 28, 52, 56, 63})


@dataclass(frozen=True)
class DeploymentIdentity:
    """Identify the deploying workflow run and any rerun of its verifier."""

    deployment_revision: str
    workflow_run_id: int
    deployment_attempt: int
    verification_attempt: int
    pages_url: str


def _retryable(error: Exception) -> bool:
    """Retry remote convergence and selected curl failures only."""
    if isinstance(error, PagesContentMismatch):
        return True
    if isinstance(error, subprocess.TimeoutExpired):
        return True
    return isinstance(error, subprocess.CalledProcessError) and error.returncode in RETRYABLE_CURL_EXITS


def _write_receipt(path: Path, evidence: dict[str, object]) -> None:
    """Replace the receipt only after the complete JSON record is written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temporary:
        staged = Path(temporary) / "receipt.json"
        staged.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        staged.replace(path)


def _bind_content_to_stage(site: Path, root: Path, deployed: str) -> ContentRevision | None:
    """Confirm the caller's staged files came from the reviewed content selection."""
    pointer = root / "site" / CONTENT_NAME
    if not (pointer.exists() or pointer.is_symlink()):
        return None
    manifest_path = pointer.with_name(MANIFEST_NAME)
    raw = manifest_path.read_bytes()
    content = read_content_revision(pointer, raw, read_manifest(raw).source_commit)
    if content is not None:
        with TemporaryDirectory() as temporary:
            expected = Path(temporary) / "site"
            build_from_source(expected, manifest_path, root=root, reviewed_ref=deployed)
            files = {path.relative_to(expected) for path in expected.rglob("*") if path.is_file()}
            staged_files = {path.relative_to(site) for path in site.rglob("*") if path.is_file()}
            if files != staged_files or any(not cmp(expected / name, site / name, shallow=False) for name in files):
                raise ValueError("Staged site differs from the reviewed content revision")
    return content


def verify_deployment(site: Path, receipt: Path, identity: DeploymentIdentity, *, root: Path | None = None) -> None:
    """Verify one approved site within a single deadline and retain the last outcome."""
    if identity.pages_url not in (PAGES, f"{PAGES}/"):
        raise ValueError("Pages deployment URL differs from the configured public site")
    if not re.fullmatch(r"[0-9a-f]{40}", identity.deployment_revision):
        raise ValueError("Expected the exact deployed Git commit")
    if identity.workflow_run_id <= 0 or not 0 < identity.deployment_attempt <= identity.verification_attempt:
        raise ValueError("Invalid Pages workflow run identity")

    raw_manifest = (site / MANIFEST_PATH).read_bytes()
    manifest = read_manifest(raw_manifest)
    evidence: dict[str, object] = {
        **asdict(identity),
        "manifest_sha256": sha256(raw_manifest).hexdigest(),
        "source_commit": manifest.source_commit,
        "guides_revision": manifest.guides_revision,
        "release_tag": manifest.release_tag,
        "workbook_sha256": manifest.artifacts[WORKBOOK],
        "status": "failed",
        "checks": 0,
    }
    deadline = monotonic() + VERIFICATION_SECONDS
    last_error: Exception | None = None
    try:
        content = _bind_content_to_stage(site, root, identity.deployment_revision) if root is not None else None
        if content:
            evidence.update(
                site_revision=content.commit, guides_revision=content.commit, content_pointer_sha256=content.sha256
            )
        for attempt in range(len(RETRY_DELAYS) + 1):
            evidence["checks"] = attempt + 1
            try:
                verify_pages(site, manifest, deadline=deadline)
            except (PagesContentMismatch, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
                if attempt == len(RETRY_DELAYS) or not _retryable(error):
                    raise
                delay = RETRY_DELAYS[attempt]
                if monotonic() + delay >= deadline:
                    raise
                print(
                    f"Pages check {attempt + 1} did not finish successfully. Retrying in {delay}s. {error}", flush=True
                )
                sleep(delay)
            else:
                evidence["status"] = "verified"
                break
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        last_error = error
        evidence["error"] = str(error)
        raise
    finally:
        try:
            _write_receipt(receipt, evidence)
        except OSError as error:
            if last_error is None:
                raise
            print(f"Could not write the Pages verification receipt. {error}", file=sys.stderr)


def main() -> None:
    """Run the anonymous deployment verifier with the workflow's explicit identity."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--deployment-revision", required=True)
    parser.add_argument("--workflow-run-id", type=int, required=True)
    parser.add_argument("--deployment-attempt", type=int, required=True)
    parser.add_argument("--verification-attempt", type=int, required=True)
    parser.add_argument("--pages-url", required=True)
    args = parser.parse_args()
    identity = DeploymentIdentity(
        args.deployment_revision,
        args.workflow_run_id,
        args.deployment_attempt,
        args.verification_attempt,
        args.pages_url,
    )
    try:
        verify_deployment(args.site, args.receipt, identity, root=ROOT)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
