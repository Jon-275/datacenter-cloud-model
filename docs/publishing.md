# Website and releases

Operational guide for repository maintainers publishing the static showcase website, synthetic four-page Investment Committee PDF/PNG previews, and checksum-verified GitHub Releases.

[Documentation hub](README.md) · [Glossary](glossary.md) · [Workbook build and test guide](../tests/README.md) · [Enterprise operations](development/enterprise-operations.md)

## Static showcase website

The public site in `site/` (`site/index.html`, `site/explorer.html`, `site/styles.css`, `site/favicon.svg`) uses pure HTML5 and CSS3 with zero JavaScript, zero external web fonts, zero forms, and zero analytics or tracking beacons. `tools/export_web_fixtures.py` renders `site/index.html` and the read-only W1 Deal & Chip Explorer (`site/explorer.html`) directly from `workbook/datacenter-neocloud-model.xlsx` so published figures never drift from the model.

Synchronize web pages, build `scratch/site`, and preview locally:

```sh
.venv/bin/python tools/export_web_fixtures.py --sync-docs
.venv/bin/python tools/build_site.py
.venv/bin/python -m http.server 8000 --directory scratch/site
```

Open `http://localhost:8000` and `http://localhost:8000/explorer.html`. `tools/build_site.py` enforces four release gates before completing:

1. **Directory safety marker:** refuses to clear a non-empty output folder unless it contains `.datacenter-model-site`.
2. **SHA-256 download parity:** copies `datacenter-neocloud-model.xlsx`, `datacenter-ic-example.pdf`, and `LICENSE` (`downloads/LICENSE.txt`) and asserts byte-for-byte `SHA-256` equality against tracked files, plus writes `.nojekyll`.
3. **Zero-JS / zero-tracker audit:** parses every generated `.html` file via `HTMLParser` and rejects `<script>`, `<form>`, `<input>`, `<iframe>`, inline event attributes, and external asset dependencies.
4. **Local link and `#fragment` resolution:** verifies every local `href`, `src`, and `#anchor` target across `index.html` and `explorer.html`.

`.github/workflows/pages.yml` builds and verifies the site on every pull request targeting `main` and deploys to GitHub Pages on pushes to `main` (**Settings -> Pages -> Source: GitHub Actions**).

## Report PDF and PNG previews

`docs/examples/datacenter-ic-example.pdf` is the four-page portrait Investment Committee packet for Deal 1 (**100 MW GB300 Self-Build**, synthetic baseline). After rebuilding the workbook, deterministically render the four-page Tagged PDF 1.7, rasterize the four metadata-stripped `1160x1500` page preview PNGs (`summary.png`, `unit-economics.png`, `capital-covenants.png`, `input-decisions.png`), and update the `1280x640` social card (`social-preview.png`) in `docs/images/`:

```sh
.venv/bin/python tools/render_ic_report.py
```

Run `.venv/bin/python -m unittest tests.test_example_pdf -v` to reconcile every PDF page token against cached `Summary` cells and inspect each rendered card for clipped numbers or wrapped headers. Keep `docs/images/social-preview.png` (`1280x640`) uploaded under **Settings -> General -> Social preview**.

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
