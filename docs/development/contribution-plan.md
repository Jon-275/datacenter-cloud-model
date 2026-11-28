# Cross-repository contribution plan

Status reviewed November 27, 2026. Use pull requests for repository changes and the maintainer identity for commits. Keep commit attribution disabled. Use synthetic fixtures for shared examples, and keep raw desktop captures with their source project.

## Verified drift rollout

All three repositories require `drift / Repository drift check` on `main`. Each ruleset expects GitHub Actions to publish the check. Each rollout kept the previous checks and review rules.

| Repository | Rollout | Hosted rehearsal | Passing push to main | Active rule |
| --- | --- | --- | --- | --- |
| financial-model | [PR #80](https://github.com/Jon-275/financial-model/pull/80) | [Draft #81](https://github.com/Jon-275/financial-model/pull/81) | [Run 46061926595](https://github.com/Jon-275/financial-model/actions/runs/46061926595) | [Ruleset 28260455](https://github.com/Jon-275/financial-model/rules/28260455) |
| datacenter-cloud-model | [PR #30](https://github.com/Jon-275/datacenter-cloud-model/pull/30) | [Draft #31](https://github.com/Jon-275/datacenter-cloud-model/pull/31) | [Run 46059568900](https://github.com/Jon-275/datacenter-cloud-model/actions/runs/46059568900) | [Ruleset 28259504](https://github.com/Jon-275/datacenter-cloud-model/rules/28259504) |
| gtm_toolkit | [PR #358](https://github.com/Jon-275/gtm_toolkit/pull/358) | [Draft #359](https://github.com/Jon-275/gtm_toolkit/pull/359) | [Run 46064072863](https://github.com/Jon-275/gtm_toolkit/actions/runs/46064072863) | [Ruleset 28261166](https://github.com/Jon-275/gtm_toolkit/rules/28261166) |

Each draft showed the same sequence. A deliberate edit to a generated skill failed the dedicated check. Adding and removing a label left that failure on the same commit. Restoring the file produced a new passing check. The drafts closed without merging. The financial-model pilot also verified that retargeting a draft to `main` starts the check. [Retargeting rehearsal](https://github.com/Jon-275/financial-model/pull/79)

## Contribution status

| Item | Status and evidence |
| --- | --- |
| Pilot the dedicated check in financial-model | Complete. The pilot proved event routing before the reusable workflow replaced it. [Pilot #76](https://github.com/Jon-275/financial-model/pull/76) |
| Share the workflow and document adoption | Complete. The shared workflow and CLI use the same immutable commit in all three callers. [Dev-loop #80](https://github.com/Jon-275/dev-loop/pull/80) |
| Improve model-change, stateful-change, and release skills | Complete. The skills cover independent comparisons, stale saved results, matched performance measurements, and release bundles. The reviewer regression test verifies coverage for configured `.bas` and `.fragment` files. [Dev-loop #81](https://github.com/Jon-275/dev-loop/pull/81) |
| Audit other required checks that can skip on label changes | Complete. The audit below matches observed GitHub job names to active requirements. |
| Separate size checks from required validation | Complete. The two rollouts preserve the existing required contexts and leave failed validation results in place when labels change. See the hosted results below. |
| Bind the datacenter release to reviewed source and published files | Complete for release integrity. A versioned manifest pins the workbook, report, previews, and guide revision. The publication verifier compared the live downloads with the manifest. [Manifest #28](https://github.com/Jon-275/datacenter-cloud-model/pull/28) · [Verifier #29](https://github.com/Jon-275/datacenter-cloud-model/pull/29) |
| Qualify datacenter desktop claims | The rebuilt candidate passed the Mac Excel and Calc calculation, covenant, and Letter PDF checks. The Calc downside IRRs reconcile, and both native prints show the complete audit signature. The download pointed to the earlier build during that check. Windows remains unverified. [Candidate evidence](desktop-verification.md#rebuilt-candidate-november-27-2026) |
| Bind GTM acceptance to the installed artifacts and saved run | Complete for the synthetic renewal-risk report. The two wheel build paths verified the source revision, artifact digests, run lineage, report integrity, and rating language. Real outcome and shadow evidence remain separate promotion inputs. [GTM #356](https://github.com/Jon-275/gtm_toolkit/pull/356) |

## Required-check audit

Before the workflow split, the audit read classic branch protection and active rulesets for each default branch. Compare the exact job name, GitHub App, and commit with the check runs from a label addition and removal. A skipped job can satisfy a GitHub required-check rule, so a label event should only report the required contexts it actually evaluates. [GitHub required-check behavior](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks#handling-skipped-but-required-checks)

| Repository | What GitHub reported on label changes | Evidence |
| --- | --- | --- |
| dev-loop | Both label runs skipped the required `check` and `hygiene / devloop doctor` jobs. The advisory changelog job also skipped, and the size check ran. | [Draft #90](https://github.com/Jon-275/dev-loop/pull/90) · [Added](https://github.com/Jon-275/dev-loop/actions/runs/46066180205) · [Removed](https://github.com/Jon-275/dev-loop/actions/runs/46066238528) |
| financial-model | The label runs skipped the advisory doctor and changelog jobs. No required context was skipped in these runs. | [Added](https://github.com/Jon-275/financial-model/actions/runs/46059039861) · [Removed](https://github.com/Jon-275/financial-model/actions/runs/46059062874) |
| datacenter-cloud-model | The label removal skipped three still-required jobs: `Model & Formula Checks`, `hygiene / devloop doctor`, and `hygiene / Changelog`. The size check ran. The earlier label-add run was superseded, and it also recorded the two hygiene skips. | [Added](https://github.com/Jon-275/datacenter-cloud-model/actions/runs/46059042944) · [Removed](https://github.com/Jon-275/datacenter-cloud-model/actions/runs/46059066674) |
| gtm_toolkit | GitHub reported a skip for the unexpanded job name `quality`. The required matrix context is `quality (3.12)`. The label runs did not publish that exact context. Neither run skipped another required context. | [Added](https://github.com/Jon-275/gtm_toolkit/actions/runs/46063101229) · [Removed](https://github.com/Jon-275/gtm_toolkit/actions/runs/46063117000) · [Matrix context](https://github.com/Jon-275/gtm_toolkit/actions/runs/46062989718) |

The audit recorded check conclusions on disposable or previously closed drafts. No merge was attempted with a skipped check as its only evidence. The dedicated drift check stayed independent from label events.

## Size workflow verification

Each repo now has one publisher for `hygiene / PR size`. The size workflow runs on code and label events. Label events leave the original validation runs alone. The workflows keep the existing required context names, publishers, and branch rules. The Datacenter callers pin the reviewed shared workflows and use the already verified CLI for their generated layout.

| Repository | Result on the unchanged draft head | GitHub evidence |
| --- | --- | --- |
| dev-loop · [PR #91](https://github.com/Jon-275/dev-loop/pull/91) | The documentation label reran size. The original code and doctor failures stayed in place. | [Draft #92](https://github.com/Jon-275/dev-loop/pull/92) · [Failed validation](https://github.com/Jon-275/dev-loop/actions/runs/46067273269) · [Label added](https://github.com/Jon-275/dev-loop/actions/runs/46067510582) · [Label removed](https://github.com/Jon-275/dev-loop/actions/runs/46067550916) · [Repaired head](https://github.com/Jon-275/dev-loop/actions/runs/46067622883) · [Merged main](https://github.com/Jon-275/dev-loop/actions/runs/46067880302) |
| datacenter-cloud-model · [PR #33](https://github.com/Jon-275/datacenter-cloud-model/pull/33) | The approval label made size pass. Removing it made size fail again. Model, doctor, and changelog kept their original failures. | [Draft #34](https://github.com/Jon-275/datacenter-cloud-model/pull/34) · [Failed validation](https://github.com/Jon-275/datacenter-cloud-model/actions/runs/46067385906) · [Label added](https://github.com/Jon-275/datacenter-cloud-model/actions/runs/46067461941) · [Label removed](https://github.com/Jon-275/datacenter-cloud-model/actions/runs/46067515442) · [Repaired head](https://github.com/Jon-275/datacenter-cloud-model/actions/runs/46067603550) · [Merged main](https://github.com/Jon-275/datacenter-cloud-model/actions/runs/46068090996) |

The repaired commits passed size and validation. Both rehearsal drafts closed without merging.

## Datacenter workbook UX

| Phase | Status |
| --- | --- |
| 1. Correct warnings, titles and links | Implemented. The rebuilt candidate shows independent lender results and engineering adjustments. Chart titles describe their series, and Summary print instructions are plain text. [Verification](desktop-verification.md#workbook-ux-candidate) |
| 2. Improve Start Here and Inputs | Implemented. Start Here leads with the first tasks. Inputs names both selections, highlights their editable sources, and keeps common links near the frozen controls. [Mac Excel and Calc verification](desktop-verification.md#workbook-first-use-candidate) |
| 3. Redesign Summary and the tagged report | The four-page redesign and shared chart ranges are implemented. The evidence records the exact rebuilt files and desktop verification. [Summary and chart evidence](desktop-verification.md#aligned-summary-charts) |
| 4. Improve supporting sheets | Implemented. Supporting sheets put their main routes in the first view. Capacity & Power opens in annual view and can show quarters while protected. [Desktop evidence](desktop-verification.md#supporting-sheet-navigation) |
| 5. Qualify and publish the matching bundle | Verified the GitHub v0.2.0 release. The [Pages downloads](https://jon-275.github.io/datacenter-cloud-model/) use the matching bundle. The participant study is pending on the released workbook. Windows remains unverified. [Release evidence](desktop-verification.md#release-v020-desktop-qualification) |

## Datacenter model and release enhancements

| Work | Result and evidence |
| --- | --- |
| Construction, GPU debt, and host leases | Only positive-capacity phases affect financing dates. The GPU loan finishes within its contracted window. Leased halls stop earning after coverage ends, and terminal value uses only continued coverage. Existing obligations remain visible. [Timeline #46](https://github.com/Jon-275/datacenter-cloud-model/pull/46) · [GPU debt #49](https://github.com/Jon-275/datacenter-cloud-model/pull/49) · [Lease coverage #53](https://github.com/Jon-275/datacenter-cloud-model/pull/53) |
| Engineering and air planning | Check actual generations in service. Identify which party needs to review fit. Treat emissions as a planning screen, reconcile collateral separately, and size fallback cooling units within their rating. [Refresh #57](https://github.com/Jon-275/datacenter-cloud-model/pull/57) · [Air screen #58](https://github.com/Jon-275/datacenter-cloud-model/pull/58) · [Cooling units #59](https://github.com/Jon-275/datacenter-cloud-model/pull/59) |
| Input and output integrity | Workbook and Python share assumption bounds. Reports detect stale saved calculation results. Return calculations verify the IRR residual and require a certified unique root. [Input rules #56](https://github.com/Jon-275/datacenter-cloud-model/pull/56) · [Report cache #50](https://github.com/Jon-275/datacenter-cloud-model/pull/50) · [IRR #60](https://github.com/Jon-275/datacenter-cloud-model/pull/60) |
| Build and publication controls | Verify all seven tracked artifacts against two clean builds and check all registered writable defaults. Recover prior output on interrupted report publication. Reconcile the deployed v0.2.0 site anonymously after Pages deployment. [Canonical builds #45](https://github.com/Jon-275/datacenter-cloud-model/pull/45) · [Synthetic defaults #47](https://github.com/Jon-275/datacenter-cloud-model/pull/47) · [Workbook staging #51](https://github.com/Jon-275/datacenter-cloud-model/pull/51) · [Report staging #54](https://github.com/Jon-275/datacenter-cloud-model/pull/54) · [Hosted Pages run](https://github.com/Jon-275/datacenter-cloud-model/actions/runs/46101682465) |
| Public guides and decision paths | Six approved guides use same-origin links. Explorer shows the active release and distinguishes required DSCR, debt-yield advisory, and engineering status. The public guide switch follows verified release publication. [Guides #48](https://github.com/Jon-275/datacenter-cloud-model/pull/48) · [Explorer #55](https://github.com/Jon-275/datacenter-cloud-model/pull/55) |
| v0.2.1 desktop qualification | Mac Excel and Calc saved and reopened all 42 cases on the same workbook. Both passed the print and matched timing checks. [Exact workbook evidence](desktop-verification.md#release-v021-desktop-qualification) |
| v0.2.1 publication | All ten GitHub release files matched the approved bundle. The Pages manifest pins the same workbook, tagged report, previews, and guide source. [Public manifest](https://jon-275.github.io/datacenter-cloud-model/downloads/release-manifest.json) · [Public downloads](https://jon-275.github.io/datacenter-cloud-model/) |

The participant study uses the checksum-verified v0.2.0 workbook. Coded results are pending. Excel for Windows remains unverified.
