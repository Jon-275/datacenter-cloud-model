"""Render reviewed workbook guides as portable static Pages content."""

from __future__ import annotations

from html import escape
from posixpath import basename, join, normpath
import re
from typing import NamedTuple
from urllib.parse import unquote, urlsplit, urlunsplit

from markdown_it import MarkdownIt
from markdown_it.token import Token

from release_manifest import ARTIFACT_SOURCES, markdown_anchor_targets, markdown_anchors, markdown_heading_anchor

PUBLIC_GUIDES = {
    "README.md": "guides/index.html",
    "getting-started.md": "guides/getting-started.html",
    "glossary.md": "guides/glossary.html",
    "model-guide.md": "guides/model-guide.html",
    "input-reference.md": "guides/input-reference.html",
    "model-methods.md": "guides/model-methods.html",
}
PAGE_PREFIX = "https://jon-275.github.io/datacenter-cloud-model/"
REPO_PREFIX = "https://github.com/Jon-275/datacenter-cloud-model/"
EVIDENCE_GUIDES = {
    "requirements-and-benchmarks.md": "guides/requirements-and-benchmarks.html",
    "workbook-schedules.md": "guides/workbook-schedules.html",
}
GITHUB_REFERENCE_VERSION = "v3"
WALKTHROUGH_ONLY_VERSION = "v4"
WALKTHROUGH = "getting-started.md"
GITHUB_REFERENCE_SECTIONS = {
    "workbook-schedules.md": "find-the-right-schedule-by-question",
    "model-methods.md": "calculation-order",
    "requirements-and-benchmarks.md": "1-how-to-use-these-benchmarks",
}
GITHUB_REFERENCE_ALIASES = {
    ("workbook-schedules.md", "checks"): "checks-how-to-audit-a-status-flag",
}
ANCHOR = re.compile(r'<a id="([a-z0-9-]+)">(?:</a>)?')


def guide_routes(version: str | None) -> dict[str, str]:
    """Return the route inventory selected by the reviewed site's opt-in marker."""
    if version is None:
        return {}
    return (
        PUBLIC_GUIDES | EVIDENCE_GUIDES
        if version in {"v2", GITHUB_REFERENCE_VERSION, WALKTHROUGH_ONLY_VERSION}
        else PUBLIC_GUIDES
    )


class RenderedGuide(NamedTuple):
    """A compiled guide and the original link destinations observed during rendering."""

    html: str
    source_links: frozenset[str]


def _render_guide_html(tokens: list[Token], index: int, *_args: object) -> str:
    """Keep only named anchors from the Markdown's inline HTML."""
    inline = tokens[index].content.strip()
    anchor = ANCHOR.fullmatch(inline)
    if anchor:
        return f'<span id="{anchor[1]}"></span>'
    if inline == "</a>" or (inline.startswith("<!--") and inline.endswith("-->")):
        return ""
    raise ValueError("Public guide contains HTML other than a named anchor or a comment")


def _public_link(link: str, routes: dict[str, str], github_sections: dict[str, dict[str, str]]) -> str | None:
    """Route local guides, approved GitHub references, and downloads."""
    url = urlsplit(link)
    if link.startswith(REPO_PREFIX):
        if EVIDENCE_GUIDES.keys() <= routes.keys() and link == f"{REPO_PREFIX}issues":
            return link
        return None
    if link.startswith(PAGE_PREFIX):
        output = unquote(url.path.removeprefix("/datacenter-cloud-model/")) or "index.html"
        if output != "index.html" and output not in ARTIFACT_SOURCES:
            raise ValueError(f"Unapproved Pages target in public guide: {link!r}")
        return urlunsplit(("", "", f"../{output}", url.query, url.fragment))
    if url.scheme or url.netloc:
        if url.scheme == "https" and url.hostname and url.username is None:
            return link
        raise ValueError(f"Unsafe public guide URL: {link!r}")
    if not url.path:
        return link

    source = normpath(unquote(url.path))
    if source in EVIDENCE_GUIDES and source not in routes:
        return None
    # Pinned guides can still link to the former ledger. Preserve their public destination.
    if source == "development/desktop-verification.md":
        return "../index.html#compatibility"
    if source in github_sections:
        fragment = unquote(url.fragment) or GITHUB_REFERENCE_SECTIONS.get(source, "")
        fragment = GITHUB_REFERENCE_ALIASES.get((source, fragment), fragment)
        if fragment not in github_sections[source]:
            raise ValueError(f"{source}: missing GitHub guide fragment #{fragment}")
        return github_sections[source][fragment]
    repo_path = normpath(join("docs", source))
    output = next((name for name, path in ARTIFACT_SOURCES.items() if path == repo_path), None)
    if output is not None:
        return urlunsplit(("", "", f"../{output}", "", url.fragment))
    if source not in routes:
        raise ValueError(f"Unapproved local target in public guide: {link!r}")
    return urlunsplit(("", "", basename(routes[source]), url.query, url.fragment))


def _link_tokens(
    tokens: list[Token], source_links: set[str], routes: dict[str, str], github_sections: dict[str, dict[str, str]]
) -> list[Token]:
    """Record and route the same parsed links through the public inventory."""
    result = []
    skip_close = False
    for token in tokens:
        if token.type == "link_open":
            href = token.attrGet("href")
            if not isinstance(href, str):
                raise ValueError("Public guide link is missing href")
            source_links.add(href)
            link = _public_link(href, routes, github_sections)
            if link is None:
                skip_close = True
                continue
            token.attrSet("href", link)
        if token.type == "link_close" and skip_close:
            skip_close = False
            continue
        result.append(token)
    return result


def _guide_page(
    markdown: str,
    routes: dict[str, str],
    github_sections: dict[str, dict[str, str]],
    *,
    documentation_url: str = "index.html",
) -> RenderedGuide:
    """Render Markdown, preserve heading slugs, and wrap wide tables for keyboard scrolling."""
    md = MarkdownIt("commonmark", {"html": True}).enable("table")
    md.renderer.rules.update(html_inline=_render_guide_html, html_block=_render_guide_html)
    tokens = md.parse(markdown)
    explicit_ids = {
        anchor[1]
        for token in tokens
        for item in (token.children or [token])
        if item.type in ("html_inline", "html_block") and (anchor := ANCHOR.fullmatch(item.content.strip()))
    }
    headings: dict[str, int] = {}
    source_links: set[str] = set()
    title: str | None = None
    table_section = "Guide table"
    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            heading = tokens[index + 1].content
            table_section = heading.replace("`", "")
            slug = markdown_heading_anchor(heading)
            if slug:
                count = headings.get(slug, 0)
                anchor_id = f"{slug}-{count}" if count else slug
                if anchor_id not in explicit_ids:
                    token.attrSet("id", anchor_id)
                headings[slug] = count + 1
            if title is None and token.tag == "h1":
                title = table_section
        if token.type == "table_open":
            token.meta["section"] = table_section
        if token.children is not None:
            token.children = _link_tokens(token.children, source_links, routes, github_sections)
    if title is None:
        raise ValueError("Public guide is missing a level-one heading")

    def open_table(items: list[Token], index: int, *_args: object) -> str:
        """Label a wide table's focusable scroll container with its section."""
        label = escape(items[index].meta["section"], quote=True)
        return f'<div class="table-scroll guide-table" role="region" aria-label="{label}" tabindex="0"><table>\n'

    def close_table(*_args: object) -> str:
        """Close a guide table and its scroll container."""
        return "</table></div>\n"

    md.renderer.rules.update(table_open=open_table, table_close=close_table)
    content = md.renderer.render(tokens, md.options, {})
    documentation_label = "Documentation on GitHub" if documentation_url.startswith(REPO_PREFIX) else "Documentation"
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} | Data Center &amp; Cloud Model</title>
  <link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="../styles.css">
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <header class="wrap">
    <a class="brand" href="../index.html">Data Center &amp; Cloud Model</a>
    <nav aria-label="Main navigation">
      <a href="{escape(documentation_url, quote=True)}">{documentation_label}</a>
      <a href="getting-started.html">Quick start</a>
      <a href="../explorer.html">Explorer</a>
    </nav>
  </header>
  <main id="main" class="wrap guide-page">
{content}  </main>
  <footer class="wrap"><a href="../downloads/LICENSE.txt">Apache 2.0 license</a></footer>
</body>
</html>
"""
    return RenderedGuide(html, frozenset(source_links))


def _guide_handoff(source: str, targets: dict[str, str]) -> str:
    """Keep old URLs and section anchors as handoffs to the reviewed Markdown."""
    default = targets.get(GITHUB_REFERENCE_SECTIONS.get(source, ""), targets[""])
    links = []
    for fragment, url in targets.items():
        if not fragment or fragment == "main":
            continue
        alias = GITHUB_REFERENCE_ALIASES.get((source, fragment), fragment)
        link = escape(targets.get(alias, url), quote=True)
        anchor = escape(fragment, quote=True)
        links.append(
            f'<p class="guide-section-handoff" id="{anchor}"><a href="{link}">Open this section on GitHub</a></p>\n'
        )
    sections = "".join(links)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Documentation on GitHub | Data Center &amp; Cloud Model</title>
  <link rel="stylesheet" href="../styles.css">
</head>
<body>
  <main id="main" class="wrap guide-page">
    <h1>Documentation on GitHub</h1>
{sections}    <p><a href="{escape(default, quote=True)}">Open the document on GitHub</a></p>
    <p><a href="getting-started.html">Follow the walkthrough</a> · <a href="../index.html">Return to the model</a></p>
  </main>
</body>
</html>
"""


def _markdown_source_links(markdown: str) -> frozenset[str]:
    """Collect links for the release asset check without rendering a repository guide."""
    tokens = MarkdownIt("commonmark").enable("table").parse(markdown)
    return frozenset(
        href
        for token in tokens
        for child in token.children or ()
        if child.type == "link_open" and (href := child.attrGet("href")) is not None
    )


def render_public_guides(
    guides: dict[str, str],
    routes: dict[str, str],
    *,
    github_revision: str | None = None,
    walkthrough_only: bool = False,
) -> dict[str, RenderedGuide]:
    """Compile the approved guides and capture their links by source filename."""
    if not routes.items() <= (PUBLIC_GUIDES | EVIDENCE_GUIDES).items():
        raise ValueError("Unapproved guide source or output path")
    if walkthrough_only and github_revision is None:
        raise ValueError("Walkthrough-only guides require a reviewed GitHub revision")
    github_sections: dict[str, dict[str, str]] = {}
    if github_revision:
        github_sources = routes.keys() - {WALKTHROUGH} if walkthrough_only else GITHUB_REFERENCE_SECTIONS
        for source in sorted(github_sources):
            url = f"{REPO_PREFIX}blob/{github_revision}/docs/{source}"
            if walkthrough_only:
                anchors = markdown_anchor_targets(guides[source])
                for canonical in tuple(anchors.values()):
                    anchors.setdefault(canonical, canonical)
            else:
                anchors = {anchor: anchor for anchor in markdown_anchors(guides[source])}
            github_sections[source] = {fragment: f"{url}#{anchors[fragment]}" for fragment in sorted(anchors)}
            github_sections[source][""] = url
    documentation_url = github_sections["README.md"][""] if walkthrough_only else "index.html"
    rendered = {}
    for source in routes:
        if walkthrough_only and source != WALKTHROUGH:
            rendered[source] = RenderedGuide(
                _guide_handoff(source, github_sections[source]), _markdown_source_links(guides[source])
            )
        else:
            rendered[source] = _guide_page(guides[source], routes, github_sections, documentation_url=documentation_url)
    return rendered
