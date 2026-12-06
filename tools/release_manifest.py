"""Read and verify the approved identity of the workbook and its release artifacts."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

MANIFEST_NAME = "release-manifest.json"
CONTENT_NAME = "content-revision.json"
CHECKSUMS_NAME = "SHA256SUMS.txt"
GUIDE_PREFIX = "https://github.com/Jon-275/datacenter-cloud-model/blob/"
RELEASE_LABEL_MARKER = "<!-- active-workbook-version -->"
PLATFORMS = {"excel_macos", "excel_windows", "libreoffice_calc"}
WORKBOOK = "downloads/datacenter-neocloud-model.xlsx"
EXPECTED_REPORT_PNGS = (
    "summary.png",
    "unit-economics.png",
    "capital-covenants.png",
    "input-decisions.png",
    "social-preview.png",
)
ARTIFACT_SOURCES = {
    WORKBOOK: "workbook/datacenter-neocloud-model.xlsx",
    "downloads/datacenter-ic-example.pdf": "docs/examples/datacenter-ic-example.pdf",
    "downloads/LICENSE.txt": "LICENSE",
    **{f"assets/{name}": f"docs/images/{name}" for name in EXPECTED_REPORT_PNGS},
}


@dataclass(frozen=True)
class ReleaseManifest:
    """Identity of the approved snapshot and its optional release tag."""

    source_commit: str
    guides_revision: str
    release_tag: str | None
    artifacts: dict[str, str]
    verified_builds: dict[str, tuple[str, str]]
    evidence_links: tuple[str, ...]


def sha256_file(path: Path) -> str:
    """Return the SHA-256 digest of a regular local file."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require_digest(path: Path, expected: str) -> None:
    """Reject files whose bytes do not match the approved digest."""
    if sha256_file(path) != expected:
        raise ValueError(f"SHA-256 mismatch for {path.name}")


def _reject_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject a JSON object that assigns a field more than once."""
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate release manifest key: {key}")
        result[key] = value
    return result


def _check_platforms(value: object, workbook_sha: str) -> dict[str, tuple[str, str]]:
    """Allow an unverified state or dated evidence for the same workbook bytes."""
    if not isinstance(value, dict) or value.keys() != PLATFORMS:
        raise ValueError("Invalid release manifest platforms")
    verified = {}
    for platform, item in value.items():
        if item == {"status": "unverified"}:
            continue
        if (
            not isinstance(item, dict)
            or item.keys() != {"status", "build", "date", "evidence", "workbook_sha256"}
            or item["status"] != "verified"
            or not all(isinstance(field, str) and field.strip() for field in item.values())
            or item["workbook_sha256"] != workbook_sha
            or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", item["date"])
        ):
            raise ValueError(f"Invalid release manifest platform evidence for {platform}")
        date.fromisoformat(item["date"])
        source = urlsplit(item["evidence"])
        if source.scheme != "https" or not source.hostname or source.username is not None:
            raise ValueError(f"Invalid release manifest platform evidence URL for {platform}")
        verified[platform] = (item["build"], item["date"])
    return verified


def read_manifest(raw: bytes) -> ReleaseManifest:
    """Read the strict schema and keep artifact paths under the project's control."""
    data = json.loads(raw, object_pairs_hook=_reject_duplicates)
    fields = {"schema_version", "release_tag", "source_commit", "guides_revision", "artifacts", "platforms"}
    if (
        not isinstance(data, dict)
        or data.keys() != fields
        or type(data["schema_version"]) is not int
        or data["schema_version"] != 1
    ):
        raise ValueError("Invalid release manifest schema")
    for key in ("source_commit", "guides_revision"):
        value = data[key]
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{40}", value):
            raise ValueError(f"Invalid release manifest {key}")
    tag = data["release_tag"]
    if tag is not None and (
        not isinstance(tag, str) or not re.fullmatch(r"v(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){2}", tag)
    ):
        raise ValueError("Invalid release manifest release_tag")
    artifacts = data["artifacts"]
    if not isinstance(artifacts, dict) or artifacts.keys() != ARTIFACT_SOURCES.keys():
        raise ValueError("Invalid release manifest artifact paths")
    if not all(isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest) for digest in artifacts.values()):
        raise ValueError("Invalid release manifest artifact digest")
    platforms = _check_platforms(data["platforms"], artifacts[WORKBOOK])
    evidence_links = tuple(dict.fromkeys(data["platforms"][name]["evidence"] for name in platforms))
    return ReleaseManifest(data["source_commit"], data["guides_revision"], tag, artifacts, platforms, evidence_links)


@dataclass(frozen=True)
class ContentRevision:
    """Identify the reviewed static site, guides, and the pointer itself."""

    commit: str
    sha256: str


def read_content_revision(path: Path, raw_manifest: bytes, source_commit: str) -> ContentRevision | None:
    """Return the reviewed site and guides pin for this exact release manifest."""
    if path.is_symlink():
        raise ValueError("The site content pointer must be a regular file")
    raw_pointer = path.read_bytes()
    data = json.loads(raw_pointer, object_pairs_hook=_reject_duplicates)
    lengths = {"source_commit": 40, "manifest_sha256": 64, "content_commit": 40}
    if (
        not isinstance(data, dict)
        or data.keys() != lengths.keys()
        or any(
            not isinstance(data[key], str) or not re.fullmatch(rf"[0-9a-f]{{{length}}}", data[key])
            for key, length in lengths.items()
        )
    ):
        raise ValueError("Invalid site content pointer")
    if data["source_commit"] != source_commit:
        return None
    if data["manifest_sha256"] != hashlib.sha256(raw_manifest).hexdigest():
        raise ValueError("The site content pointer does not match the release manifest digest")
    return ContentRevision(data["content_commit"], hashlib.sha256(raw_pointer).hexdigest())


def markdown_heading_anchor(heading: str, *, github: bool = False) -> str:
    """Normalize a heading using either the original Pages IDs or GitHub spacing."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading)
    text = unescape(re.sub(r"[*_`~]", "", text)).strip().lower()
    # GitHub keeps both spaces surrounding removed punctuation such as an ampersand.
    return re.sub(r"\s" if github else r"\s+", "-", re.sub(r"[^\w\s-]", "", text))


def markdown_anchor_targets(raw: str) -> dict[str, str]:
    """Map explicit anchors and original Pages heading IDs to GitHub destinations."""
    raw = re.sub(r"<!--.*?-->", "", raw, flags=re.DOTALL)
    raw = re.sub(r"^(?:```|~~~).*?^(?:```|~~~)\s*$", "", raw, flags=re.MULTILINE | re.DOTALL)
    explicit = re.findall(r'<a\s+[^>]*?(?:id|name)=["\']([^"\']+)["\']', raw, flags=re.IGNORECASE)
    anchors = {anchor: anchor for anchor in explicit}
    counts: dict[str, int] = {}
    github_counts: dict[str, int] = {}
    for heading in re.findall(r"^#{1,6}\s+(.+?)\s*#*$", raw, flags=re.MULTILINE):
        base = markdown_heading_anchor(heading)
        if base:
            count = counts.get(base, 0)
            counts[base] = count + 1
            github_base = markdown_heading_anchor(heading, github=True)
            github_count = github_counts.get(github_base, 0)
            github_counts[github_base] = github_count + 1
            pages_id = f"{base}-{count}" if count else base
            github_id = f"{github_base}-{github_count}" if github_count else github_base
            anchors.setdefault(pages_id, github_id)
    return anchors


def markdown_anchors(raw: str) -> set[str]:
    """Collect explicit anchors and the original Pages heading IDs."""
    return set(markdown_anchor_targets(raw))


def release_checksums(manifest: ReleaseManifest) -> bytes:
    """Render checksums in the flat filename layout of the GitHub release bundle."""
    entries = sorted((Path(relative).name, digest) for relative, digest in manifest.artifacts.items())
    return "".join(f"{digest}  {name}\n" for name, digest in entries).encode("ascii")


def pin_guides(html: str, revision: str) -> str:
    """Pin links to the repository's documentation while preserving fragments."""
    return html.replace(f"{GUIDE_PREFIX}main/docs/", f"{GUIDE_PREFIX}{revision}/docs/")


def git_blob(root: Path, revision: str, relative: str) -> bytes:
    """Read an approved source file without executing code from that revision."""
    entry = subprocess.check_output(
        ["git", "-C", str(root), "ls-tree", "-z", revision, "--", f":(literal){relative}"],
        timeout=10,
    )
    if entry.count(b"\0") != 1 or not entry.startswith((b"100644 blob ", b"100755 blob ")):
        raise ValueError(f"Expected a regular source file at {revision}:{relative}")
    return subprocess.check_output(
        ["git", "-C", str(root), "cat-file", "blob", f"{revision}:{relative}"],
        timeout=10,
    )


def resolve_commit(root: Path, revision: str) -> str:
    """Resolve a Git revision to the full hash of a commit."""
    return subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}"],
        text=True,
        timeout=10,
    ).strip()


def main() -> None:
    """Write an activation candidate manifest from reviewed Git contents."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="Reviewed commit containing the release artifacts and site.")
    parser.add_argument("--guides", help="Reviewed guide revision, defaulting to the artifact source.")
    parser.add_argument("--tag", required=True, help="Proposed immutable GitHub release tag.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    try:
        source = resolve_commit(root, args.source)
        payload = {
            "schema_version": 1,
            "release_tag": args.tag,
            "source_commit": source,
            "guides_revision": resolve_commit(root, args.guides) if args.guides else source,
            "artifacts": {
                name: hashlib.sha256(git_blob(root, source, relative)).hexdigest()
                for name, relative in sorted(ARTIFACT_SOURCES.items())
            },
            "platforms": {name: {"status": "unverified"} for name in sorted(PLATFORMS)},
        }
        raw = json.dumps(payload, indent=2) + "\n"
        read_manifest(raw.encode("utf-8"))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")
    print(raw, end="")


if __name__ == "__main__":
    main()
