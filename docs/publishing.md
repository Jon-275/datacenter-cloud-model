# Website, PDF rendering and visual design standards

Maintainer guide for publishing the static website, rendering the four-page summary PDF and PNG previews, enforcing visual design standards, and cutting checksum-verified releases.

[Documentation](README.md) · [Glossary](glossary.md) · [Workbook build and test guide](../tests/README.md) · [Enterprise operations](development/enterprise-operations.md)

## Visual, report and dashboard design standards

Every workbook view, printed summary page, and web table follows three design standards enforced in code and CI:

### 1. Clear hierarchy and cognitive limits
- **Lead with key results (`60-second rule`):** Page 1 of `Summary` (`Summary!B5`) and `site/index.html` show check status, project and equity [IRRs](glossary.md#irr), and unit [TCO](glossary.md#tco) vs. contracted rate before presenting multi-year tables.
- **Lead with four measures or fewer.** Pair costs with prices in the same units. Pair DSCR with the active floor. Group related links into three or four clear tasks.
- **Open sections with a plain-English summary:** Start each tab and method section with a direct summary sentence rather than mechanical template labels.

### 2. Visual encoding and decluttering (`data-to-ink ratio`)
- **Accurate visual channels:** Use position and length encodings (zero-baseline bar and column charts for comparisons; line series for 10-year trajectories). Never use 3D charts, gauges, dual-pie charts, or truncated bar baselines.
- **Eliminate chart clutter:** Use horizontal Arial tick labels, direct unit titles (`$M`, `%`, `$/1M Tokens`), muted light gridlines, and descriptive alt text; stack native Excel charts **below** source tables so time-series columns never collide.
- **Progressive disclosure:** Highlight primary return and cost drivers in teal on `Summary` Page 4 and `Inputs`, and keep quarterly detail (`Cols O:BB`) in the schedule outline. The rebuilt Capacity & Power sheet opens at outline level `1` for the annual view.

### 3. Colorblind-safe semantics and accessibility
- **Use text for every status.** Pair high-contrast colors with labels such as `PASS`, `REVIEW`, and `FAIL`.
- **Consistent spreadsheet conventions:** Blue text on soft blue fill marks editable inputs; black text marks same-sheet formulas; dark green text marks cross-sheet links.

### Pre-release visual & story QA checklist
- [ ] **Quick scan:** Can a reader state Deal 1's check status, IRR, unit margin, and covenant headroom from `Summary` Page 1 in under 60 seconds?
- [ ] **Driver clarity:** Are the teal-highlighted primary drivers immediately distinguishable against white rows on Page 4 (`input-decisions.png`)?
- [ ] **Chart hygiene:** Do all bar axes start at zero, use horizontal labels, and sit stacked below tables with zero overlapping text?
- [ ] **Print fidelity:** Does `Summary` render cleanly across 4 portrait `Letter`/`A4` pages ending with Page 4 (*Active Model Assumptions*)?
- [ ] **Accessibility & zero-JS:** Do `site/index.html` and `site/explorer.html` pass landmark, contrast, sticky-column, and zero-script checks?
- [ ] **Working links & CI audit:** Do the active download links, pinned guide anchors, and `tests/test_docs_and_claims.py` checks pass?

## Static showcase website

The public site in `site/` uses HTML and CSS with no JavaScript, external web fonts, forms, or tracking. `tools/export_web_fixtures.py` renders both pages from the tracked workbook. The site builder serves the reviewed source commit in `site/release-manifest.json`. A new workbook or site source can merge to `main` while the previous bundle stays live.

Install the site dependencies in a fresh checkout, build `scratch/site`, and preview locally. If the workbook environment is already set up with `uv sync --locked`, start with the build command.

```sh
uv sync --locked --only-group site
.venv/bin/python tools/build_site.py
.venv/bin/python -m http.server 8000 --directory scratch/site
```

Open `http://localhost:8000` and `http://localhost:8000/explorer.html`. `tools/build_site.py` enforces four release gates before completing:

1. **Directory safety marker:** refuses to clear a non-empty output folder unless it contains `.datacenter-model-site`.
2. **Release identity.** Reads the workbook, report, license, previews, and site sources from the manifest's exact Git commit. Checks each approved digest before and after copying. Publishes the manifest and checksums in `downloads/`. A matching content pointer selects the reviewed pages and guides separately. Otherwise the manifest selects the site and `guides_revision`. Only approved guide routes can be rendered. Keep the historical archive out of downloads, search indexes and navigation.
3. **Zero-JS / zero-tracker audit:** parses every generated `.html` file via `HTMLParser` and rejects `<script>`, `<form>`, `<input>`, `<iframe>`, inline event attributes, and external asset dependencies.
4. **Local link and `#fragment` resolution:** verifies every local `href`, `src`, and `#anchor` target across the homepage, Explorer, and any published guide pages.

`.github/workflows/pages.yml` builds and verifies the site on every pull request targeting `main` and deploys to GitHub Pages on pushes to `main` (**Settings -> Pages -> Source: GitHub Actions**).

## Report PDF and PNG previews

`docs/examples/datacenter-ic-example.pdf` is the four-page portrait financial summary for Deal 1 (**100 MW GB300 Self-Build**, synthetic baseline). After rebuilding the workbook, render the four-page Tagged PDF 1.7, rasterize the four metadata-stripped `1160x1500` page preview PNGs (`summary.png`, `unit-economics.png`, `capital-covenants.png`, `input-decisions.png`), and update the `1280x640` social card (`social-preview.png`) in `docs/images/`:

```sh
.venv/bin/python tools/render_ic_report.py
```

Run `.venv/bin/python -m unittest tests.test_example_pdf -v` to reconcile every PDF page token against cached `Summary` cells and inspect each card for clipped numbers or wrapped headers. Keep `docs/images/social-preview.png` (`1280x640`) uploaded under **Settings -> General -> Social preview**.

## Cut a verified GitHub release

1. Merge the release candidate through a PR. Run the checks in the [maintainer guide](../tests/README.md) on the resulting reviewed `main` commit. Record the last verified deployment commit, its receipt, the raw manifest digest and the optional content pointer digest. Preserve those exact files for recovery. Require the [desktop and usability checks](development/enterprise-operations.md#3-desktop-it-compatibility-and-rollback) for the candidate workbook. Only claim validation for the bytes tested.
2. Generate a candidate manifest from the reviewed artifact commit. Use a tag of the form `vMAJOR.MINOR.PATCH`. If the guides are approved at a different commit, add `--guides GUIDE_REVISION`. Use a checkout with the reviewed commits available.

```sh
uv sync --locked --only-group site
mkdir -p scratch
.venv/bin/python tools/release_manifest.py --source REVIEWED_COMMIT --tag vMAJOR.MINOR.PATCH > scratch/candidate.json
.venv/bin/python tools/build_site.py --manifest scratch/candidate.json --reviewed-ref origin/main --output scratch/release-site
.venv/bin/python tools/check_public_release.py --site scratch/release-site
```

3. For each verified platform, record the build, date, HTTPS evidence link, and exact workbook digest under its `platforms` entry. Rebuild the candidate site after any manifest update. Retain the unverified state where evidence is missing.
4. Attach the contents of `scratch/release-site/downloads/` and the report PNGs from `scratch/release-site/assets/` to the release at the reviewed source commit. The release uses flat filenames. The supplied `SHA256SUMS.txt` covers the workbook, PDF, license, and all five previews in that flat layout.
5. Run `.venv/bin/python tools/check_public_release.py --site scratch/release-site --github` after publishing. The check uses the authenticated GitHub CLI to resolve the tag, confirm the exact attachment list, and redownload each asset. Keep the previous site active until this succeeds.
6. Open a separate activation PR replacing `site/release-manifest.json` with `scratch/candidate.json`. On `main`, **Verify deployed Pages** rebuilds the exact deployment commit and compares the live files, including public guides. Allow up to two minutes for the anonymous check and CDN retries. Check the Actions run summary or its Pages verification receipt for the deployment commit, workflow attempt, and manifest digest. The job fails if differences remain.

For a manual follow-up, rebuild with the active manifest and run `.venv/bin/python tools/check_public_release.py --github --pages` to check the hosted release and site against that build.

### Update the site and guides without changing downloads

Merge the site and guide edits first. In a second PR, set `site/content-revision.json` to the active manifest's `source_commit`, its SHA-256 as `manifest_sha256`, and the reviewed copy commit as `content_commit`. The site uses that commit for pages and guides. Downloads and the public release manifest still come from the approved release.

For the walkthrough-only site, update detailed documentation in `docs/`. Pages points readers to the reviewed GitHub files. Old guide URLs and section bookmarks show a short link to the corresponding GitHub document.

Save a draft pointer to `scratch/content-revision.json`. Build the preview with `.venv/bin/python tools/build_site.py --content scratch/content-revision.json --reviewed-ref origin/main`. Verify that the deployment receipt identifies the content commit and pointer digest.

### Recover a verified deployment

1. Find the last passing **Verify deployed Pages** receipt. Match the deployment commit, manifest digest and content pointer digest to the saved files. The workbook evidence must match its SHA-256.
2. For a copy defect, restore the matching pointer or its previous absence in a PR. For a download defect, restore the manifest and pointer together from that deployment. Preserve the raw manifest bytes. Leave published tags and release files intact.
3. Build the proposed selection with `.venv/bin/python tools/build_site.py --reviewed-ref origin/main`. Run `.venv/bin/python tools/check_public_release.py --github` to compare the staged bundle with the published assets. Stop on any mismatch.
4. After merge, check the new deployment receipt and run `.venv/bin/python tools/check_public_release.py --github --pages` against the verified build. Confirm public downloads and guide bookmarks without signing in. If the earlier bundle also fails, investigate the mismatch and prepare a reviewed correction under a new version.

## Repository metadata

Keep the repository About description, GitHub Pages link (`https://jon-275.github.io/datacenter-cloud-model/`), social preview card, and topics current: `data-center`, `financial-modeling`, `project-finance`, `gpu-cloud`, `unit-economics`, `excel`, and `infrastructure-finance`.
