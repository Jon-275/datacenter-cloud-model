"""Build and verify the dependency-free static showcase site and W1 explorer."""

from __future__ import annotations

import argparse
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
import os
from pathlib import Path
from posixpath import dirname, join, normpath
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit

from public_guides import (
    GITHUB_REFERENCE_SECTIONS,
    GITHUB_REFERENCE_VERSION,
    PAGE_PREFIX,
    WALKTHROUGH,
    WALKTHROUGH_ONLY_VERSION,
    guide_routes,
    render_public_guides,
)
from release_manifest import (
    ARTIFACT_SOURCES,
    CHECKSUMS_NAME,
    CONTENT_NAME,
    ContentRevision,
    EXPECTED_REPORT_PNGS,
    GUIDE_PREFIX,
    MANIFEST_NAME,
    RELEASE_LABEL_MARKER,
    ReleaseManifest,
    git_blob,
    markdown_anchor_targets,
    markdown_anchors,
    pin_guides,
    read_content_revision,
    read_manifest,
    release_checksums,
    require_digest,
    sha256_file,
)

ROOT = Path(__file__).resolve().parents[1]
SITE_MARKER = ".datacenter-model-site"
SITE_HTML_FILES: tuple[str, ...] = ("index.html", "explorer.html")
SITE_STATIC_FILES: tuple[str, ...] = (*SITE_HTML_FILES, "styles.css")
SITE_SOURCES = tuple(f"site/{name}" for name in (*SITE_STATIC_FILES, "favicon.svg"))
FORBIDDEN_HTML_TAGS: frozenset[str] = frozenset(
    {"script", "style", "base", "form", "input", "textarea", "select", "iframe", "object", "embed"}
)
_EXTERNAL_CSS_URL_RE = re.compile(
    r"url\(\s*['\"]?\s*(?:https?:|//|javascript:|vbscript:|data:)",
    re.IGNORECASE,
)
_EXTERNAL_SVG_HREF_RE = re.compile(
    r"\b(?:xlink:)?href\s*=\s*['\"]\s*(?:https?:|//|javascript:|vbscript:|data:)",
    re.IGNORECASE,
)


class _SiteAuditParser(HTMLParser):
    """Collect element IDs, local/external references, and forbidden HTML constructs."""

    def __init__(self, source_name: str) -> None:
        super().__init__(convert_charrefs=True)
        self.source_name = source_name
        self.ids: set[str] = set()
        self.duplicate_ids: list[str] = []
        self.references: list[tuple[str, str, str, dict[str, str]]] = []
        self.violations: list[str] = []
        self.public_guides: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        if tag_l in FORBIDDEN_HTML_TAGS:
            self.violations.append(f"{self.source_name}: forbidden <{tag_l}> element")

        attr_map: dict[str, str] = {}
        for k, v in attrs:
            key_l = k.lower()
            val_s = "" if v is None else v
            attr_map[key_l] = val_s
            if key_l.startswith("on"):
                self.violations.append(f"{self.source_name}: forbidden inline event attribute {key_l!r}")
            if key_l == "id" and val_s:
                if val_s in self.ids:
                    self.duplicate_ids.append(val_s)
                self.ids.add(val_s)

        if tag_l == "meta" and "http-equiv" in attr_map:
            self.violations.append(f"{self.source_name}: forbidden <meta http-equiv=...> directive")
        if tag_l == "meta" and attr_map.get("name") == "datacenter-public-guides":
            guide_version = attr_map.get("content")
            if self.public_guides or guide_version not in {
                "v1",
                "v2",
                GITHUB_REFERENCE_VERSION,
                WALKTHROUGH_ONLY_VERSION,
            }:
                self.violations.append(f"{self.source_name}: invalid public guide format marker")
            self.public_guides = guide_version

        if "style" in attr_map:
            style_low = attr_map["style"].lower()
            if any(tok in style_low for tok in ("url(", "@import", "expression(", "javascript:", "vbscript:", "data:")):
                self.violations.append(f"{self.source_name}: forbidden construct in inline style attribute")

        for ref_attr in ("href", "src", "action", "formaction"):
            if ref_attr in attr_map:
                self.references.append((tag_l, ref_attr, attr_map[ref_attr], attr_map))

        if "srcset" in attr_map:
            raw_srcset = attr_map["srcset"].strip()
            if not raw_srcset:
                self.violations.append(f"{self.source_name}: empty srcset on <{tag_l}>")
            else:
                for candidate in raw_srcset.split(","):
                    parts = candidate.strip().split()
                    self.references.append((tag_l, "srcset", parts[0] if parts else "", attr_map))


def _audit_css_and_svg_assets(output: Path) -> None:
    """Verify all .css and .svg assets contain zero @import, @font-face, scripts, or external URLs."""
    for asset_path in sorted(output.rglob("*")):
        if asset_path.is_symlink():
            raise ValueError(f"Symlink forbidden inside built site directory: {asset_path}")
        if not asset_path.is_file():
            continue
        suffix = asset_path.suffix.lower()
        if suffix not in (".css", ".svg"):
            continue

        rel_name = asset_path.relative_to(output).as_posix()
        raw_text = asset_path.read_text(encoding="utf-8")
        stripped_text = re.sub(r"/\*.*?\*/", "", raw_text, flags=re.DOTALL)

        for variant in (raw_text, stripped_text):
            low = variant.lower()
            if "@import" in low:
                raise ValueError(f"{rel_name}: forbidden @import rule")
            if "@font-face" in low:
                raise ValueError(f"{rel_name}: forbidden @font-face rule")
            if _EXTERNAL_CSS_URL_RE.search(variant):
                raise ValueError(f"{rel_name}: forbidden external or active url(...) reference")

        if suffix == ".svg":
            svg_low = raw_text.lower()
            for bad_svg in ("<script", "<foreignobject", "<iframe", "javascript:", "vbscript:", "data:text/html"):
                if bad_svg in svg_low:
                    raise ValueError(f"{rel_name}: forbidden SVG construct {bad_svg!r}")
            if re.search(r"\bon[a-z]+\s*=", svg_low):
                raise ValueError(f"{rel_name}: forbidden inline event handler in SVG")
            if _EXTERNAL_SVG_HREF_RE.search(raw_text):
                raise ValueError(f"{rel_name}: forbidden external href in SVG")


def _site_guide_version(index: Path) -> str | None:
    """Read the homepage marker to select guide routing."""
    parser = _SiteAuditParser(index.name)
    parser.feed(index.read_text(encoding="utf-8"))
    return parser.public_guides


def guide_html_files(output: Path) -> tuple[str, ...]:
    """List the guide routes declared by the rendered homepage."""
    return (
        tuple(guide_routes(_site_guide_version(output / "index.html")).values()) if (output / "guides").is_dir() else ()
    )


def verify_site_html(
    output: Path, *, skipped_optional: set[str] | None = None, evidence_links: tuple[str, ...] = ()
) -> None:
    """Parse generated HTML/CSS/SVG assets and assert zero forbidden constructs and 100% local link validity."""
    output = output.resolve()
    skipped = skipped_optional or set()
    _audit_css_and_svg_assets(output)

    parsers: dict[Path, _SiteAuditParser] = {}
    for html_name in (*SITE_HTML_FILES, *guide_html_files(output)):
        cand = output / html_name
        if cand.is_symlink():
            raise ValueError(f"Symlink forbidden for HTML entry: {cand}")
        html_path = cand.resolve()
        if not html_path.is_relative_to(output) or not html_path.is_file():
            raise FileNotFoundError(f"Missing generated HTML page: {html_path}")
        parser = _SiteAuditParser(html_name)
        parser.feed(html_path.read_text(encoding="utf-8"))
        if parser.violations:
            raise ValueError("; ".join(parser.violations))
        if parser.duplicate_ids:
            raise ValueError(f"{html_name}: duplicate id attributes: {parser.duplicate_ids}")
        parsers[html_path] = parser

    home = parsers[output / "index.html"]
    for link in evidence_links:
        if link.startswith(PAGE_PREFIX):
            home.references.append(("a", "href", link.removeprefix(PAGE_PREFIX) or "./", {}))

    for html_path, parser in parsers.items():
        for tag_l, ref_attr, raw_val, _attr_map in parser.references:
            val = raw_val.strip()
            if not val:
                raise ValueError(f"{parser.source_name}: empty {ref_attr} on <{tag_l}>")
            if val.lower().startswith(("javascript:", "data:", "vbscript:")):
                raise ValueError(f"{parser.source_name}: unsafe scheme in {ref_attr}={val!r}")

            url = urlsplit(val)
            if url.scheme or url.netloc:
                if tag_l == "link" or ref_attr in ("src", "srcset", "action", "formaction"):
                    raise ValueError(f"{parser.source_name}: external asset dependency forbidden on <{tag_l}>: {val!r}")
                if url.scheme.lower() not in ("http", "https"):
                    raise ValueError(f"{parser.source_name}: disallowed URL scheme in {ref_attr}={val!r}")
                continue

            if url.path in ("./", "."):
                target = (output / "index.html").resolve()
            elif url.path:
                raw_target = html_path.parent / unquote(url.path)
                if raw_target.is_symlink():
                    raise ValueError(f"{parser.source_name}: symlink target forbidden: {val!r}")
                target = raw_target.resolve()
            else:
                target = html_path

            if not target.is_relative_to(output):
                raise ValueError(f"{parser.source_name}: path escapes site root: {val!r}")

            if target.is_dir():
                target = (target / "index.html").resolve()
                if not target.is_relative_to(output):
                    raise ValueError(f"{parser.source_name}: directory index escapes site root: {val!r}")

            rel_posix = target.relative_to(output).as_posix()
            if rel_posix in skipped:
                continue
            if not target.is_file():
                raise ValueError(f"{parser.source_name}: missing local site target {val!r} ({rel_posix})")

            if url.fragment:
                if target not in parsers:
                    raise ValueError(f"{parser.source_name}: fragment #{url.fragment} targets non-HTML {rel_posix}")
                if url.fragment not in parsers[target].ids:
                    raise ValueError(
                        f"{parser.source_name}: missing fragment #{url.fragment} in {target.name} "
                        f"(available: {sorted(parsers[target].ids)})"
                    )


def _render_compatibility(html: str, manifest: ReleaseManifest) -> str:
    """Render the compatibility section from the evidence for the selected workbook."""
    marker = "<!-- desktop-validation -->"
    if marker in html:
        validation = " Validated on Mac." if "excel_macos" in manifest.verified_builds else ""
        return html.replace(marker, f"<p>Use desktop Excel with Automatic calculation.{validation}</p>")
    platforms = {
        "excel_macos": "Excel for Mac",
        "excel_windows": "Excel for Windows",
        "libreoffice_calc": "LibreOffice Calc",
    }
    lines = []
    for key, label in platforms.items():
        evidence = manifest.verified_builds.get(key)
        status = f"verified on {evidence[1]} ({escape(evidence[0])})" if evidence else "unverified"
        lines.append(f"<li>{label} is {status}.</li>")
    for before, after in (
        ("Desktop Excel for Mac &amp; Windows · LibreOffice Calc · No macros required", "Macro-free Excel workbook"),
        ("Supported spreadsheets and model boundaries.", "Spreadsheet verification and model scope."),
        (
            "Check supported Excel and LibreOffice versions, accounting rules, and project-specific items left for separate analysis.",
            "See verified spreadsheet builds, accounting rules, and items that need separate analysis.",
        ),
        ("Which spreadsheet applications are supported?", "Which spreadsheet applications were verified?"),
    ):
        html = html.replace(before, after)
    evidence_html = f'<p>No macros are required. <a href="downloads/{MANIFEST_NAME}">See release evidence</a>.</p><ul>{"".join(lines)}</ul>'
    html, count = re.subn(
        r"<p>Desktop Microsoft Excel on macOS and 64-bit Windows[^\n]*</p>", lambda _: evidence_html, html
    )
    if count != 1:
        raise ValueError("Expected one spreadsheet verification block in the site source")
    return html


def build(
    output: Path,
    *,
    root: Path = ROOT,
    allow_missing_pdf: bool = False,
    guide_pages: dict[str, str] | None = None,
    content: ContentRevision | None = None,
) -> dict[str, str]:
    """Stage static site into a sibling temp dir, verify HTML/CSS/SVG & hashes, and atomically swap into `output`."""
    root = root.resolve()
    output = output.resolve()
    marker = output / SITE_MARKER

    if output.exists() and any(output.iterdir()):
        if not marker.is_file():
            raise ValueError(
                f"Choose an empty directory or an existing generated site directory containing {SITE_MARKER}"
            )

    manifest_path = root / "site" / MANIFEST_NAME
    legacy_fixture = allow_missing_pdf and root != ROOT and not manifest_path.exists()
    raw_manifest = None if legacy_fixture else manifest_path.read_bytes()
    manifest = read_manifest(raw_manifest) if raw_manifest is not None else None
    if manifest is not None:
        for name, source in ARTIFACT_SOURCES.items():
            require_digest(root / source, manifest.artifacts[name])

    output.parent.mkdir(parents=True, exist_ok=True)
    stage_dir = output.parent / f".{output.name}.tmp"
    if stage_dir.exists():
        shutil.rmtree(stage_dir)

    skipped_optional: set[str] = set()
    verified_hashes: dict[str, str] = {}
    guide_version = _site_guide_version(root / "site" / "index.html") if guide_pages else None
    routes = guide_routes(guide_version)
    try:
        stage_dir.mkdir(parents=True, exist_ok=True)
        (stage_dir / SITE_MARKER).touch()

        for name in SITE_STATIC_FILES:
            src_file = root / "site" / name
            if not src_file.is_file():
                raise FileNotFoundError(f"Missing site source file: {src_file}")
            if manifest is not None and name in SITE_HTML_FILES:
                html = src_file.read_text(encoding="utf-8")
                label = (
                    f"Workbook {escape(manifest.release_tag)}"
                    if manifest.release_tag
                    else "Unreleased workbook snapshot"
                )
                html = html.replace(
                    RELEASE_LABEL_MARKER,
                    f'<p class="requirements"><a href="downloads/{MANIFEST_NAME}">{label}</a></p>',
                )
                guides_revision = content.commit if content else manifest.guides_revision
                if guide_pages:
                    for source, public in routes.items():
                        href = f"{GUIDE_PREFIX}main/docs/{source}"
                        github_guide = (guide_version == WALKTHROUGH_ONLY_VERSION and source != WALKTHROUGH) or (
                            guide_version == GITHUB_REFERENCE_VERSION and source in GITHUB_REFERENCE_SECTIONS
                        )
                        if github_guide:
                            default_section = GITHUB_REFERENCE_SECTIONS.get(source)
                            if default_section:
                                html = html.replace(f'href="{href}"', f'href="{href}#{default_section}"')
                            html = html.replace(href, f"{GUIDE_PREFIX}{guides_revision}/docs/{source}")
                        else:
                            html = html.replace(href, public)
                else:
                    html = pin_guides(html, guides_revision)
                if name == "index.html":
                    html = _render_compatibility(html, manifest)
                (stage_dir / name).write_text(html, encoding="utf-8")
            else:
                shutil.copy2(src_file, stage_dir / name)
        if guide_pages:
            if guide_pages.keys() != set(routes.values()):
                raise ValueError("Public guide pages do not match the approved inventory")
            (stage_dir / "guides").mkdir()
            for name, page in guide_pages.items():
                (stage_dir / name).write_text(page, encoding="utf-8")

        assets = stage_dir / "assets"
        assets.mkdir(exist_ok=True)
        favicon_src = root / "site" / "favicon.svg"
        if not favicon_src.is_file():
            raise FileNotFoundError(f"Missing site favicon: {favicon_src}")
        shutil.copy2(favicon_src, assets / "favicon.svg")

        images_dir = root / "docs" / "images"
        if manifest is not None:
            for name in EXPECTED_REPORT_PNGS:
                shutil.copy2(images_dir / name, assets / name)
        elif images_dir.is_dir():
            for png_path in sorted(images_dir.glob("*.png")):
                shutil.copy2(png_path, assets / png_path.name)

        for png_name in EXPECTED_REPORT_PNGS:
            if not (assets / png_name).is_file():
                if allow_missing_pdf:
                    skipped_optional.add(f"assets/{png_name}")
                elif png_name != "social-preview.png":
                    raise FileNotFoundError(f"Missing required report preview image: {images_dir / png_name}")

        downloads = stage_dir / "downloads"
        downloads.mkdir(exist_ok=True)
        download_sources: dict[str, Path] = {
            "datacenter-neocloud-model.xlsx": root / "workbook" / "datacenter-neocloud-model.xlsx",
            "datacenter-ic-example.pdf": root / "docs" / "examples" / "datacenter-ic-example.pdf",
            "LICENSE.txt": root / "LICENSE",
        }

        for dl_name, src_path in download_sources.items():
            if not src_path.is_file():
                if allow_missing_pdf and dl_name in ("datacenter-ic-example.pdf", "LICENSE.txt"):
                    skipped_optional.add(f"downloads/{dl_name}")
                    continue
                raise FileNotFoundError(f"Missing required download artifact: {src_path}")

            dst_path = downloads / dl_name
            shutil.copy2(src_path, dst_path)
            src_sha = sha256_file(src_path)
            dst_sha = sha256_file(dst_path)
            if src_sha != dst_sha:
                raise ValueError(f"SHA-256 mismatch copying {dl_name}: {src_sha} != {dst_sha}")
            verified_hashes[dl_name] = dst_sha

        if manifest is not None:
            for name, digest in manifest.artifacts.items():
                require_digest(stage_dir / name, digest)
            (downloads / MANIFEST_NAME).write_bytes(raw_manifest)
            (downloads / CHECKSUMS_NAME).write_bytes(release_checksums(manifest))

        (stage_dir / ".nojekyll").touch()
        verify_site_html(
            stage_dir,
            skipped_optional=skipped_optional,
            evidence_links=manifest.evidence_links if manifest and content else (),
        )

        backup_dir = output.parent / f".{output.name}.old"
        if backup_dir.exists():
            shutil.rmtree(backup_dir)
        if output.exists():
            os.replace(output, backup_dir)
        try:
            os.replace(stage_dir, output)
        except BaseException:
            if backup_dir.exists() and not output.exists():
                os.replace(backup_dir, output)
            raise
        finally:
            if backup_dir.exists():
                shutil.rmtree(backup_dir, ignore_errors=True)
    except BaseException:
        if stage_dir.exists():
            shutil.rmtree(stage_dir, ignore_errors=True)
        raise

    if skipped_optional:
        print(
            f"Built site at {output} ({len(verified_hashes)} verified downloads; "
            f"{len(skipped_optional)} pre-PDF optional artifacts skipped: {sorted(skipped_optional)})"
        )
    else:
        print(f"Built site and verified local links and {len(verified_hashes)} download hashes: {output}")
    return verified_hashes


def build_from_source(
    output: Path,
    manifest_path: Path,
    *,
    root: Path = ROOT,
    reviewed_ref: str | None = None,
    content_path: Path | None = None,
) -> dict[str, str]:
    """Build the approved site copy and immutable release downloads."""
    raw = manifest_path.read_bytes()
    manifest = read_manifest(raw)
    active_manifest = root / "site" / MANIFEST_NAME
    active_content = active_manifest.with_name(CONTENT_NAME)
    explicit_content = content_path is not None
    if (
        content_path is None
        and manifest_path.resolve() == active_manifest.resolve()
        and (active_content.exists() or active_content.is_symlink())
    ):
        content_path = active_content
    copy = read_content_revision(content_path, raw, manifest.source_commit) if content_path else None
    if explicit_content and copy is None:
        raise ValueError("The requested site content pointer belongs to a different release source")
    site_revision = copy.commit if copy else manifest.source_commit
    guides_revision = copy.commit if copy else manifest.guides_revision
    if reviewed_ref is not None:
        for revision in {manifest.source_commit, site_revision, guides_revision}:
            if (
                subprocess.run(
                    ["git", "-C", str(root), "merge-base", "--is-ancestor", revision, reviewed_ref],
                    timeout=10,
                ).returncode
                != 0
            ):
                raise ValueError(f"Release revision {revision} is outside reviewed history")
    with TemporaryDirectory() as temporary:
        snapshot = Path(temporary)
        guides: set[tuple[str, str]] = set()
        public_guides: str | None = None
        sources = {name: site_revision for name in SITE_SOURCES} | {
            name: manifest.source_commit for name in ARTIFACT_SOURCES.values()
        }
        for relative, revision in sources.items():
            destination = snapshot / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            blob = git_blob(root, revision, relative)
            destination.write_bytes(blob)
            if relative.removeprefix("site/") in SITE_HTML_FILES:
                parser = _SiteAuditParser(relative)
                parser.feed(blob.decode("utf-8"))
                if parser.violations:
                    raise ValueError("; ".join(parser.violations))
                if relative == "site/index.html":
                    public_guides = parser.public_guides
                prefix = f"{GUIDE_PREFIX}main/docs/"
                for _, attribute, href, _ in parser.references:
                    if attribute == "href" and href.startswith(prefix):
                        target = urlsplit(href.removeprefix(prefix))
                        guides.add((unquote(target.path), unquote(target.fragment)))
        routes = guide_routes(public_guides)
        walkthrough_only = public_guides == WALKTHROUGH_ONLY_VERSION
        github_references = public_guides == GITHUB_REFERENCE_VERSION or walkthrough_only
        if github_references:
            guides = {(guide, fragment or GITHUB_REFERENCE_SECTIONS.get(guide, "")) for guide, fragment in guides}
        if routes:
            if any(guide not in routes for guide, _ in guides):
                raise ValueError("A site guide link points outside the public guide inventory")
            guides.update((name, "") for name in routes)
        markdown_docs: dict[str, str] = {}
        for guide, fragment in sorted(guides):
            path = f"docs/{guide}"
            if guide not in markdown_docs:
                markdown_docs[guide] = git_blob(root, guides_revision, path).decode("utf-8")
            markdown = markdown_docs[guide]
            if fragment:
                anchors = (
                    markdown_anchor_targets(markdown).values()
                    if walkthrough_only and guide != WALKTHROUGH
                    else markdown_anchors(markdown)
                )
                if fragment not in anchors:
                    raise ValueError(f"Missing pinned guide anchor {guide}#{fragment}")

        github_revision = guides_revision if github_references else None
        rendered = (
            render_public_guides(
                markdown_docs, routes, github_revision=github_revision, walkthrough_only=walkthrough_only
            )
            if routes
            else {}
        )
        for guide, markdown in markdown_docs.items():
            links = sorted(rendered[guide].source_links) if routes else re.findall(r"\]\(([^\s)]+)", markdown)
            for link in links:
                url = urlsplit(link)
                if url.scheme or url.netloc:
                    continue
                linked_path = normpath(join(dirname(f"docs/{guide}"), unquote(url.path)))
                for name, source in ARTIFACT_SOURCES.items():
                    if (
                        linked_path == source
                        and sha256(git_blob(root, guides_revision, source)).hexdigest() != manifest.artifacts[name]
                    ):
                        raise ValueError(f"Pinned guide {guide} links to different bytes for {source}")
        (snapshot / "site" / MANIFEST_NAME).write_bytes(raw)
        pages = {routes[guide]: page.html for guide, page in rendered.items()}
        return build(output, root=snapshot, guide_pages=pages, content=copy)


def main() -> None:
    """CLI entry point for building the static showcase site."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "scratch" / "site")
    parser.add_argument("--manifest", type=Path, default=ROOT / "site" / MANIFEST_NAME)
    parser.add_argument("--content", type=Path, help="Stage a reviewed site and guide pointer.")
    parser.add_argument("--reviewed-ref", help="Require all selected commits to be on this branch.")
    args = parser.parse_args()
    try:
        build_from_source(args.output, args.manifest, reviewed_ref=args.reviewed_ref, content_path=args.content)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
