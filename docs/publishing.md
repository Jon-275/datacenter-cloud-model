# Website, releases and visual design standards

Maintainer guide for publishing the static showcase site, rendering the four-page Investment Committee PDF/PNG previews, enforcing report and visual design standards, and cutting checksum-verified GitHub Releases.

[Documentation hub](README.md) · [Glossary](glossary.md) · [Workbook build and test guide](../tests/README.md) · [Enterprise operations](development/enterprise-operations.md)

## Visual, report and dashboard design standards

Every workbook view, printed IC page, and web table follows three design standards enforced in code and CI:

### 1. Decision-first hierarchy and cognitive limits
- **Lead with the verdict (`60-second rule`):** Page 1 of `Summary` (`Summary!B5`) and `site/index.html` state the overall reconciliation status, project/equity [IRRs](glossary.md#irr), and unit [TCO](glossary.md#tco) vs. contracted rate before showing multi-year tables.
- **Respect working-memory limits (`<= 7` headline KPIs, `<= 4` routing chunks):** Keep executive KPI blocks to `5-7` decision metrics paired with explicit benchmarks (`TCO` vs. `Rate`, `DSCR` vs. `1.25x` covenant floor), and group navigation choices into `3-4` role/task chunks rather than ungrouped lists.
- **Require a user story per view:** Every documented tab and schedule states **Decision supported** (what choice the reader makes and what action follows a warning).

### 2. Visual encoding and decluttering (`data-to-ink ratio`)
- **Accurate visual channels:** Use position and length encodings (zero-baseline bar and column charts for comparisons; line series for 10-year trajectories). Never use 3D charts, gauges, dual-pie charts, or truncated bar baselines.
- **Eliminate chart clutter:** Use horizontal Arial tick labels, direct unit titles (`$M`, `%`, `$/1M Tokens`), muted light gridlines, and descriptive alt text; stack native Excel charts **below** source tables so time-series columns never collide.
- **Progressive disclosure:** Keep quarterly detail (`Cols O:BB`) inside collapsible Excel Column Group `[1]` so schedules open cleanly as 10-year annual tables while keeping all 40 quarters one click away.

### 3. Colorblind-safe semantics and accessibility
- **Never rely on color alone:** Roughly `9%` of men and `0.5%` of women have color-vision deficiency. Every status indicator pairs high-contrast semantic fill/text (`>= 4.5:1` WCAG 2.2 AA) with explicit words (`PASS`, `ALL CHECKS PASS`, `AUTO-RETROFIT`, `SLAB-UPGRADED`, `REVIEW`, `FAIL`).
- **Consistent spreadsheet conventions:** Blue text on soft blue fill marks editable inputs; black text marks same-sheet formulas; dark green text marks cross-sheet links.

### Pre-release visual & story QA checklist
- [ ] **60-second scan:** Can an executive state Deal 1's verdict, IRR, unit margin, and covenant headroom from `Summary` Page 1 in under 60 seconds?
- [ ] **Zero silent numbers:** Does every walkthrough probe state *why* the metric moved and the resulting *decision takeaway*?
- [ ] **Chart hygiene:** Do all bar axes start at zero, use horizontal labels, and sit stacked below tables with zero overlapping text?
- [ ] **Print fidelity:** Does `Summary` render cleanly across 4 portrait `Letter`/`A4` pages ending with Page 4 (*Input & Financing Decisions Record*)?
- [ ] **Accessibility & zero-JS:** Do `site/index.html` and `site/explorer.html` pass landmark, contrast, sticky-column, and zero-script checks?
- [ ] **Automated CI audit:** Does `tests/test_docs_and_claims.py` pass all seven pillars with zero remediation warnings?

## Static showcase website

The public site in `site/` (`site/index.html`, `site/explorer.html`, `site/styles.css`, `site/favicon.svg`) uses pure HTML5 and CSS3 with zero JavaScript, zero external web fonts, zero forms, and zero tracking beacons. `tools/export_web_fixtures.py` renders both pages directly from `workbook/datacenter-neocloud-model.xlsx` so published figures never drift from the model.

Synchronize web pages, build `scratch/site`, and preview locally:

```sh
.venv/bin/python tools/export_web_fixtures.py --sync-docs
.venv/bin/python tools/build_site.py
.venv/bin/python -m http.server 8000 --directory scratch/site
```

Open `http://localhost:8000` and `http://localhost:8000/explorer.html`. `tools/build_site.py` enforces four release gates before completing:

1. **Directory safety marker:** refuses to clear a non-empty output folder unless it contains `.datacenter-model-site`.
2. **SHA-256 download parity:** copies `datacenter-neocloud-model.xlsx`, `datacenter-ic-example.pdf`, and `LICENSE` (`downloads/LICENSE.txt`) and verifies byte-for-byte `SHA-256` equality against tracked files, plus writes `.nojekyll`.
3. **Zero-JS / zero-tracker audit:** parses every generated `.html` file via `HTMLParser` and rejects `<script>`, `<form>`, `<input>`, `<iframe>`, inline event attributes, and external asset dependencies.
4. **Local link and `#fragment` resolution:** verifies every local `href`, `src`, and `#anchor` target across `index.html` and `explorer.html`.

`.github/workflows/pages.yml` builds and verifies the site on every pull request targeting `main` and deploys to GitHub Pages on pushes to `main` (**Settings -> Pages -> Source: GitHub Actions**).

## Report PDF and PNG previews

`docs/examples/datacenter-ic-example.pdf` is the four-page portrait Investment Committee packet for Deal 1 (**100 MW GB300 Self-Build**, synthetic baseline). After rebuilding the workbook, render the four-page Tagged PDF 1.7, rasterize the four metadata-stripped `1160x1500` page preview PNGs (`summary.png`, `unit-economics.png`, `capital-covenants.png`, `input-decisions.png`), and update the `1280x640` social card (`social-preview.png`) in `docs/images/`:

```sh
.venv/bin/python tools/render_ic_report.py
```

Run `.venv/bin/python -m unittest tests.test_example_pdf -v` to reconcile every PDF page token against cached `Summary` cells and inspect each card for clipped numbers or wrapped headers. Keep `docs/images/social-preview.png` (`1280x640`) uploaded under **Settings -> General -> Social preview**.

## Cut a verified GitHub release

1. Run the complete build, privacy, PDF, documentation, and site verification suite on the reviewed `main` commit (`../tests/README.md`).
2. Tag the exact reviewed commit using semantic versioning (`vMAJOR.MINOR.PATCH`: patch for defect fixes, minor for backward-compatible capabilities, major for breaking schema or tab changes).
3. Generate `SHA256SUMS.txt` covering the release artifacts:

```sh
cp LICENSE LICENSE.txt
shasum -a 256 workbook/datacenter-neocloud-model.xlsx docs/examples/datacenter-ic-example.pdf LICENSE.txt > SHA256SUMS.txt
```

4. Attach `datacenter-neocloud-model.xlsx`, `datacenter-ic-example.pdf`, `LICENSE.txt`, and `SHA256SUMS.txt` to the GitHub Release, recording verified Excel versions and changelog notes.
5. Publish the release, download the hosted `.xlsx` and `.pdf`, and verify `shasum -a 256 -c SHA256SUMS.txt` matches cleanly.

## Repository metadata

Keep the repository About description, GitHub Pages link (`https://jon-275.github.io/datacenter-cloud-model/`), social preview card, and topics current: `data-center`, `financial-modeling`, `project-finance`, `gpu-cloud`, `unit-economics`, `excel`, and `infrastructure-finance`.
