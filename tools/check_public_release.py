"""Compare a built release bundle with GitHub and GitHub Pages."""

from __future__ import annotations

import argparse
from filecmp import cmp
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

from build_site import ROOT, SITE_STATIC_FILES, guide_html_files, verify_site_html
from release_manifest import (
    CHECKSUMS_NAME,
    MANIFEST_NAME,
    ReleaseManifest,
    read_manifest,
    release_checksums,
    require_digest,
)

REPO = "Jon-275/datacenter-cloud-model"
PAGES = "https://jon-275.github.io/datacenter-cloud-model"
MANIFEST_PATH = f"downloads/{MANIFEST_NAME}"
CHECKSUMS_PATH = f"downloads/{CHECKSUMS_NAME}"


class PagesContentMismatch(ValueError):
    """The live Pages response differs from the approved staging file."""


def verify_staged_site(site: Path, manifest: ReleaseManifest) -> None:
    """Verify the complete staged bundle before comparing it with live publication."""
    for relative, digest in manifest.artifacts.items():
        require_digest(site / relative, digest)
    if (site / CHECKSUMS_PATH).read_bytes() != release_checksums(manifest):
        raise ValueError("Staged checksums differ from the approved manifest")


def verify_release_downloads(site: Path, release: Path, manifest: ReleaseManifest, resolved_commit: str) -> None:
    """Verify the release tag's commit, flat asset checksums, and every downloaded byte."""
    if manifest.release_tag is None:
        raise ValueError("The staged snapshot is unpublished")
    if resolved_commit != manifest.source_commit:
        raise ValueError("GitHub tag does not resolve to the approved source commit")
    verify_staged_site(site, manifest)
    for relative, digest in manifest.artifacts.items():
        require_digest(release / Path(relative).name, digest)
    for metadata in (MANIFEST_PATH, CHECKSUMS_PATH):
        if not cmp(site / metadata, release / Path(metadata).name, shallow=False):
            raise ValueError(f"GitHub {Path(metadata).name} differs from the approved metadata")


def verify_github(site: Path, manifest: ReleaseManifest) -> None:
    """Re-download the published GitHub release with read-only GitHub authentication."""
    tag = manifest.release_tag
    if tag is None:
        raise ValueError("The staged snapshot is unpublished")
    state = json.loads(
        subprocess.check_output(
            ["gh", "release", "view", tag, "--repo", REPO, "--json", "isDraft,tagName,assets"],
            timeout=30,
        )
    )
    if not isinstance(state, dict) or state.get("isDraft") is not False or state.get("tagName") != tag:
        raise ValueError("GitHub release is not published with the approved tag")
    expected = [Path(relative).name for relative in (*manifest.artifacts, MANIFEST_PATH, CHECKSUMS_PATH)]
    assets = state.get("assets")
    if (
        not isinstance(assets, list)
        or not all(isinstance(asset, dict) and isinstance(asset.get("name"), str) for asset in assets)
        or sorted(asset["name"] for asset in assets) != sorted(expected)
    ):
        raise ValueError("The GitHub release asset inventory differs from the approved bundle")
    commit = subprocess.check_output(
        ["gh", "api", f"repos/{REPO}/commits/tags/{tag}", "--jq", ".sha"],
        text=True,
        timeout=30,
    ).strip()
    with TemporaryDirectory() as temporary:
        download = ["gh", "release", "download", tag, "--repo", REPO, "--dir", temporary]
        for name in expected:
            download.extend(("--pattern", name))
        subprocess.run(download, check=True, timeout=60)
        verify_release_downloads(site, Path(temporary), manifest, commit)
    print(f"Verified GitHub release {tag} at {commit}")


def verify_pages(site: Path, manifest: ReleaseManifest, *, deadline: float | None = None) -> None:
    """Compare the deployed Pages site and every release artifact to staged bytes."""
    verify_staged_site(site, manifest)
    verify_site_html(site)
    files = (
        MANIFEST_PATH,
        *SITE_STATIC_FILES,
        *guide_html_files(site),
        "assets/favicon.svg",
        *manifest.artifacts,
        CHECKSUMS_PATH,
    )
    with TemporaryDirectory() as temporary:
        downloaded = Path(temporary) / "download"
        for relative in files:
            remaining = 35 if deadline is None else min(35, deadline - monotonic())
            if remaining <= 0:
                raise TimeoutError(f"Pages verification deadline exceeded before fetching {relative}")
            staged = site / relative
            remote = "" if relative == "index.html" else relative
            subprocess.run(
                [
                    "curl",
                    "--disable",
                    "--fail",
                    "--silent",
                    "--show-error",
                    "--location",
                    "--proto",
                    "=https",
                    "--proto-redir",
                    "=https",
                    "--connect-timeout",
                    "5",
                    "--max-time",
                    f"{max(0.001, min(30, remaining)):.3f}",
                    "--max-filesize",
                    str(staged.stat().st_size),
                    "--output",
                    str(downloaded),
                    f"{PAGES}/{remote}",
                ],
                check=True,
                timeout=remaining,
            )
            if not cmp(staged, downloaded, shallow=False):
                raise PagesContentMismatch(f"GitHub Pages differs from staging at {relative}")
    print(f"Verified GitHub Pages against approved build at {site}")


def main() -> None:
    """Select the publication surfaces to check without modifying either surface."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=ROOT / "scratch/site")
    parser.add_argument("--github", action="store_true", help="Check the published GitHub release and tag.")
    parser.add_argument("--pages", action="store_true", help="Check GitHub Pages and its downloads.")
    args = parser.parse_args()
    try:
        manifest = read_manifest((args.site / MANIFEST_PATH).read_bytes())
        verify_staged_site(args.site, manifest)
        if args.github:
            verify_github(args.site, manifest)
        if args.pages:
            verify_pages(args.site, manifest)
        if not args.github and not args.pages:
            print(f"Verified staged release files at {args.site}")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
