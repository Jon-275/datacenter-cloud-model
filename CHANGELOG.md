# Changelog

## [Unreleased]

### Breaking changes

### Added

### Changed

### Fixed

### Security

## 0.7.0 - 2026-12-17

### Added

- Compare Base and Downside on page one of Summary. See the change in sponsor returns, equity, peak borrowing and debt coverage.
- Rank individual risks by return, equity or coverage. Test limits for selling price, electricity cost, delay and utilization in Excel.
- Record dated evidence for each deal and scenario. See which key terms still need review.

### Changed

- Choose the deal, ownership and start year by name on Corporate Roll-Up. Trace managed and consolidated capacity to parent cash.
- Follow the leased offer from the first quote to a four-page report and compare the results with the investment memo.
- Run tests in parallel on one CI runner and check that each test runs once.

### Fixed

- Flag invalid site inputs and withhold the portfolio’s headline capacity, parent cash and equity value. Detailed schedules can still show partial totals.
- Keep a separately repriced stress case distinct from Downside on the same offer.

## 0.6.0 - 2026-12-17

### Added

- Choose the deal and scenario by name. Deal Setup links each term to its editable cell.
- Compare the same investment under Base, Upside, Downside, Delay and a separate Custom scenario. See which assumptions have the largest effect on sponsor returns.
- Review the evidence each open item needs and who should follow up.
- Use the optional investment analyst to document terms, test break-even points and reproduce the case files, memo and slides.

### Changed

- Start Here and the walkthrough take you from the starting case to the printed Summary. Explorer compares the five Base examples.
- The detailed guides stay in the repository. The website links to the version that matches the download.

### Fixed

- Invalid deal terms and missing catalog rates withhold affected returns. Each edit link is checked against the cell shown in its label.

## 0.5.0 - 2026-12-16

### Added

- Choose the first and last years for the debt coverage test. Compare combined coverage with the lowest quarterly ratio and see which quarters qualify.
- Look up the source, date and units for key assumptions. The walkthrough and workbook guide explain how to check a case before sharing it.

### Changed

- The portfolio now calculates each campus at its own size and age. Parent cash flow reflects ownership shares, joint venture fees and claims at sale.
- The website keeps the walkthrough next to the workbook, Summary PDF and Explorer. Detailed schedules and methods open on GitHub.
- Reports and charts use common definitions for each measure, period and unit. The build reuses unchanged formulas across cases and checks the exported results.
- Construction, operations, financing, tax and return calculations have separate tests. Repository checks now run together. Model and release changes receive additional review.

### Fixed

- Project returns exclude construction interest from investment, depreciation and salvage. A sale settles unearned advances and unpaid equipment invoices. Liquidation also settles trade balances.
- Customer advances are checked against each commitment, even for small fleets. An excessive advance leaves a liability and prevents the workbook from reporting returns.
- Receivables and payables follow invoice dates. Sponsor distributions respect the cash reserve. Each year-end sale uses cash before the ordinary distribution.
- The workbook distinguishes an invalid covenant period from a period with no debt service. It explains unavailable returns, flags invalid campus inputs and shows unpaid claims.
- Cash tax deductions are separate from the deferred tax allowance. The MI455X bandwidth assumption is now 23.3 TB/s per GPU.

### Security

- Workbook privacy checks now include comments on reported measures.

## [0.4.0] - 2026-12-05

### Breaking changes


### Added


### Changed

- Keep the workbook, Summary PDF, Explorer, and walkthrough on the website. Open detailed schedules, methods, and benchmarks on GitHub.
- Reduce workbook build time by parsing formulas once and minimizing changes to worksheet XML.
- Verify that all twelve scenario tests reuse the compiled formulas.


### Fixed

- Explain the Explorer comparisons, tariff, and development spread in plain language. Name both review links in the walkthrough and trim repeated instructions.
- Include the powered-idle electricity and water cost when sizing integrated property loans at low demand.
- Size benchmark debt separately for each accelerator and allocate interest over scheduled opening balances.
- Support zero-demand scenarios with powered idle load, preserve fractional site capacity, and correct sustained sponsor equity payback and construction timing.
- Keep property loan interest fixed when testing GPU debt spreads.
- Reconcile the portfolio to live quarterly cases and align its ownership cash flows. Add explicit exit, property debt, annual tax, and tax cohort assumptions.
- Include fixed corporate costs in the debt-spread margin and cooling-related depreciation and loan interest in the cooling screen. State the scope of each sensitivity grid.
- Clarify the Explorer comparisons, the walkthrough IRR benchmark, and construction interest in the debt schedule.
- Validate workbook case edits, recalculation, and four-page Letter printing in Excel for Mac.


### Security

## [0.3.1] - 2026-12-04

### Breaking changes


### Added


### Changed


### Fixed

- **Guide follow-up.** Explain the air evidence route through Checks and give the optional GPU life input and reset.
- **First-time analyst walkthrough.** Clarified portfolio capacity, kept the quarter visible on Summary page 4, explained Downside pricing, and made the leased-site data and return links explicit.


### Security

## [0.3.0] - 2026-12-04

### Breaking changes


### Added

- Put the site or host air review on Summary page 1 and link cooling and slab checks to their design evidence. Show peak debt and collateral with calendar periods, expose the required coverage calculation, and link a sponsor cash-flow bridge.
- Report active costs and contribution on their billing basis, with additive components for token serving and property metrics for landlord cases. Add a dated capacity and site-action handoff, distinguish chart cost components, and identify the annual periods included in the combined coverage test.
- Compare the active case with three dated synthetic reference snapshots on Sensitivities. The panel shows sponsor equity IRR, sponsor equity invested, peak debt and required DSCR with signed changes, case assumptions and the source workbook revision and SHA-256.
- Show peak debt on Summary page 1 for the active deal and stress. The figure is the highest combined quarter-end balance of PropCo senior and GPU delayed-draw debt across the 40-quarter forecast.


### Changed

- Add a visible analyst workflow from case selection through review, comparison and print. Scope the master verdict, link to open actions and supporting evidence, and mark edited case assumptions in the report.
- **Inputs navigation.** Frozen links open the committed chip-hour pricing, token pricing and landlord rent assumptions. Text beside the deal and scenario selectors identifies which source column to edit.
- Retire the Reflection pull request job and keep review labels tied to the remaining automated reviewer.
- Activate the published v0.2.1 workbook, tagged report, previews, and guides on GitHub Pages.
- Publish the verified v0.3.0 workbook, tagged Summary report, previews, and guides on GitHub Pages.


### Fixed

- Align the website walkthrough, workbook navigation, check evidence, and published Summary report.
- Wrap long check names and warnings so the full text is visible at the existing column widths.
- Show both effective committed rates after stress in the assumptions report. Label the unstressed override and show when refresh is off. Display effective rates to three decimals in Inputs and Summary so equivalent calculations show the same rate in desktop and generated reports.


### Security

## [0.2.1] - 2026-11-27

### Breaking changes


### Added

- Verify the exact public Pages deployment after publishing and retain a receipt with the approved manifest digest.


### Changed

- Label Explorer Base Case comparisons, show lender and engineering decisions separately, explain debt yield's sizing and advisory roles, and display the active workbook release by the download.
- Activate the published v0.2.0 workbook, report, previews, and guides on GitHub Pages.


### Fixed

- Exclude zero-capacity phase dates from financing, collateral release and contract expiry checks.
- Label modeled generator emissions and lead times as planning estimates. Require site air review separately from the collateral and accounting check.
- Size fallback cooling units with whole racks within each unit's modeled power rating. Flag rack power above the unit rating for engineering review.
- Stop leased compute capacity and earned revenue at host lease expiry. Flag uncovered compute commitments and preserve their outstanding obligations in the workbook.
- End contracted GPU debt payments by the last compute contract quarter and show when a one-quarter term has no eligible term loan.
- Verify project and sponsor IRRs against the quarterly cash flows. Recover a unique root when the spreadsheet solver returns an inaccurate rate, and show why IRR is unavailable when the root cannot be confirmed.
- Isolate workbook staging so concurrent builds can finish safely and a failed build preserves the previous output.
- Serve approved workbook guides on GitHub Pages and correct the operating-mode and assumption cell references.
- Report cooling and slab adjustments for deployed hardware. Show the affected equipment and its first active quarter in Checks.
- Verify saved Summary formulas against current inputs before exporting the PDF and previews.
- Apply the workbook's input rules in Python. Reject unknown fields, invalid selectors, out-of-range values, and campuses without active capacity before calculation.
- Stage the PDF and previews together and preserve the prior report files if generation or promotion fails.
- **Verify tracked release artifacts.** Compare the workbook, tagged PDF, and all five previews byte for byte with two clean builds in the canonical CI environment.


### Security

- **Verify synthetic defaults on every editable sheet.** Compare workbook inputs and editable coordinates with a clean build before release. Private local copies can still use custom values.

## [0.2.0] - 2026-11-27


### Breaking changes


### Added

- **Versioned ModelContracts/v1 and symbolic WorkbookRegistry.** Adds tools/contracts.py (DEAL_PRESETS, active ScenarioSnapshot digests, and WorkbookRegistry) with unit tests.
- **Modular multi-campus Corporate Portfolio Engine and lazy AST evaluation.** Adds `tools/corporate_engine.py` (`1..N` regional clusters across Wholly-Owned, Consolidated VIE w/ NCI, and Equity-Method JV modes, HoldCo L/C escrow substitution, convertible notes, and `IRC Sec. 172` `80%` NOL cap), ADR `0005`, and `O(1)` lazy `INDEX`/`CHOOSE`/`SUM` evaluation in `tools/excel_eval.py`.
- **Project council, architecture decisions, and enterprise delivery blueprint.** Adds the 9-role / 5-reviewer `devloop` council (`devloop/council/*.md`), 4 architecture decision records (`docs/decisions/0001..0004-*.md`), `.github/workflows/council.yml`, stacked-PR and doc-test execution in `.github/workflows/ci.yml`, `ModelContracts/v1` and enterprise governance specifications (`docs/development/`), and `tests/test_council_health.py`.
- Add Apache-2.0 license, synthetic-reproduction GitHub issue templates, locked PDF/PNG verification dependencies, and atomic/non-complex formula evaluation guards.
- **13-sheet Data Center, Neocloud & Compute Financial Model.** Adds the 40-quarter `.xlsx` compiler (`tools/`), 9-platform accelerator and 4-tier cooling physics catalogs, three-statement and lender covenant schedules, topological formula evaluator (`excel_eval.py`), 12-scenario verification suite (`tests/verify_workbook.py`), and benchmark documentation (`docs/`).
- Compare published GitHub release assets and Pages files against the approved local build.
- Add Start Here/Appendix builders, native openpyxl stacked chart helpers, and single-pass OOXML layout, validation, and passwordless protection modules.
- **Pre-compiled AST Excel formula evaluator.** Upgrades tools/excel_eval.py with string concatenation, TEXT/ISBLANK/COUNTA/SUMPRODUCT, deterministic zip output, and CompiledWorkbook AST evaluation.
- Add enterprise .xlsx/.pdf/.png privacy gate, deterministic 4-page Tagged PDF 1.7 IC report renderer, PNG previews, and independent vector-bar reconciliation tests.
- Pin the site workbook, report, previews, and guides to a reviewed release manifest. Check staged and live files against the same approved bundle.
- Add structural, chart, ECMA-376 OOXML layout, data-validation, and passwordless sheet-protection regression suites against the 15-tab workbook.
- Add zero-JS WCAG 2.2 AA static showcase website, cell-reconciled Deal and Chip Explorer, 5-pillar documentation/claims verifier, and Tier-1 CI artifact parity gates.
- Author tab-ordered user-first and maintainer documentation suite for the 15-tab model, input dictionary, methodology, schedules, and release publishing.
- Migrate the workbook to the 15-tab decision-first architecture with 5-deal x 4-stress Inputs, 4-page IC Summary, EC-01..EC-10 accounting and physics parity, and 144-state invariant tests.
- **17-tab `ModelContracts/v2` workbook with `Pre-NTP & Queue Security` and `Corporate Roll-Up`.** Adds Appendix Tab 9 (`Pre-NTP & Queue Security`: EPA Title V / Tier-4 SCR `NOx` physics, FERC/ISO & retail `ESA` collateral, `Standby L/C` vs. `Restricted Cash`, `HV MPT` slot deposits, `ASC 805-50` connection rights, and `ASC 410-20` `ARO` accretion) and Tab 7 (`Corporate Roll-Up`), re-renders the 4-page Tagged IC PDF and static Explorer, and grounds `[1]..[37]` SEC EDGAR and FERC/PJM/ERCOT citations.


### Changed

- Add `Data Centers (N)` and variable `MW / Data Center` scaling to `Corporate Roll-Up` (`corporate_engine.py` & `sheets_corporate.py`), rewrite the `README.md` summary in a logical structure, rename the site link to `"Open the website"`, and standardize website and documentation phrasing on `"No macros required"`.
- Add a plain-language glossary (`docs/glossary.md`) covering all model acronyms and domain terms, reorganize the documentation suite around the six designed workflows with row-level Tab 7 and Tab 9 input dictionaries, and enforce glossary coverage, audience boundaries, and sentence-length clarity in `tests/test_docs_and_claims.py`.
- Simplify `docs/model-methods.md`, `docs/requirements-and-benchmarks.md`, `docs/development/enhancement-plan.md`, and `tests/README.md` in plain language, align all four `ModelContracts/v2` accounting/check rules, and deduplicate repeated 17-tab walkthrough prose while preserving `[1]..[37]` primary citations.
- Incorporate cognitive-load chunking (`4`-role Guided Safari router and `Top-10` 80/20 input shortlist), Business Model Canvas and MECE return-driver framing, `Decision supported` user stories across all 17 tab guides, `Intuition -> Equation -> Deal 1 Worked Check` methodology structure, `Setup -> Change -> Decision Takeaway` walkthrough storytelling, and automated CI visual/story design checks with remediation hints.
- Format `## Sources` in `docs/requirements-and-benchmarks.md` as a proper Markdown numbered list (`1.` through `37.`, one clickable reference per line) so entries do not collapse into a single paragraph.
- Fix GitHub workbook download links (`?raw=1`), remove the internal Wave-2 architecture record from user documentation, and rewrite guides in natural human-written prose with automated link and terminology checks.
- Run size checks separately so adding or removing a label leaves model, doctor, and changelog verdicts intact.
- Make campus and portfolio sizing modular across `1` to `N` data centers and variable megawatt capacities (`Inputs` `campus_dc_count` + per-DC phase MW, `Unit Economics` active campus envelope, `Sensitivities` dynamic campus CapEx, and `Corporate Roll-Up` `Data Centers (N)` x `MW / DC` columns), rewrite the `README.md` top summary in a logical order, rename the site link to `"Open the website"`, and standardize on `"No macros required"`.
- Replace informal wording across the workbook, four-page summary PDF, and static website with institutional financial terminology, highlight the exact Top 10 primary drivers in high-contrast teal on Summary Page 4 (`[Top 10]`), and replace the dead `/releases` link on `site/index.html`.
- Remove `[Top 10]` row tags and `Top 10` header labels across the workbook (`Inputs` and `Summary` Page 4), four-page PDF/PNGs, website, and documentation while keeping the clean mint-teal visual highlight on the primary drivers.
- Use the shared repository drift check to validate generated files independently of pull request label events.
- Add a 4-role Guided Safari router and 4-operating-mode Business Model Canvas table to `site/index.html`, and add `Decision Takeaway` callouts, baseline focal shading, and inline cost bars (`All-In $/hr` and `TCO $/1M Tok`) to `site/explorer.html`.
- Align Summary and tagged PDF chart labels, values, fiscal periods, units, and the active DSCR floor.
- Clarify the four-page Summary and tagged report with active case context, mode-specific economics, and a readable audit record.
- Bring underwriting, capital, and portfolio navigation into the first view and pilot annual-first Capacity & Power on protected sheets.
- Apply cognitive-load chunking, `80/20` Top-10 driver highlighting, BLUF takeaway titles, `Decision Takeaway` callout banners, active-SKU preattentive bar focus, `1.25x` lender-floor reference lines, and an 8th native Pre-NTP collateral chart across `workbook/datacenter-neocloud-model.xlsx`, `docs/examples/datacenter-ic-example.pdf`, and `docs/images/*.png`.
- Simplify Start Here and make the active deal, scenario, and editable source columns clear on Inputs.


### Fixed

- Retry downside IRR calculations with a negative quarterly guess, show unavailable returns explicitly, and give the scenario signature its own printable Summary row.
- Show model integrity, required DSCR, debt-yield advice and engineering adjustments separately in the workbook report. Use chart titles that describe the plotted values, and keep Summary print instructions separate from workbook links.


### Security
