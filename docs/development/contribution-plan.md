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
| Bind the datacenter release to reviewed source and published files | Complete for release integrity. A versioned manifest pins the workbook, report, previews, and guide revision. The publication verifier compared the live downloads with the manifest. [Manifest #28](https://github.com/Jon-275/datacenter-cloud-model/pull/28) · [Verifier #29](https://github.com/Jon-275/datacenter-cloud-model/pull/29) |
| Qualify datacenter desktop claims | Open. Record the application version, date, exact workbook digest, and result for an investment decision from input through Summary, covenant result, and PDF. Mac Excel, Windows Excel, and Calc desktop compatibility remain unverified in the release record. |
| Bind GTM acceptance to the installed artifacts and saved run | Complete for the synthetic renewal-risk report. The two wheel build paths verified the source revision, artifact digests, run lineage, report integrity, and rating language. Real outcome and shadow evidence remain separate promotion inputs. [GTM #356](https://github.com/Jon-275/gtm_toolkit/pull/356) |

## Required-check audit

Read classic branch protection and active rulesets for each default branch. Compare the exact job name, GitHub App, and commit with the check runs from a label addition and removal. A skipped job can satisfy a GitHub required-check rule, so a label event should only report the required contexts it actually evaluates. [GitHub required-check behavior](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks#handling-skipped-but-required-checks)

| Repository | What GitHub reported on label changes | Evidence |
| --- | --- | --- |
| dev-loop | Both label runs skipped the required `check` and `hygiene / devloop doctor` jobs. The advisory changelog job also skipped, and the size check ran. | [Draft #90](https://github.com/Jon-275/dev-loop/pull/90) · [Added](https://github.com/Jon-275/dev-loop/actions/runs/46066180205) · [Removed](https://github.com/Jon-275/dev-loop/actions/runs/46066238528) |
| financial-model | The label runs skipped the advisory doctor and changelog jobs. No required context was skipped in these runs. | [Added](https://github.com/Jon-275/financial-model/actions/runs/46059039861) · [Removed](https://github.com/Jon-275/financial-model/actions/runs/46059062874) |
| datacenter-cloud-model | The label removal skipped three still-required jobs: `Model & Formula Checks`, `hygiene / devloop doctor`, and `hygiene / Changelog`. The size check ran. The earlier label-add run was superseded, and it also recorded the two hygiene skips. | [Added](https://github.com/Jon-275/datacenter-cloud-model/actions/runs/46059042944) · [Removed](https://github.com/Jon-275/datacenter-cloud-model/actions/runs/46059066674) |
| gtm_toolkit | GitHub reported a skip for the unexpanded job name `quality`. The required matrix context is `quality (3.12)`. The label runs did not publish that exact context. Neither run skipped another required context. | [Added](https://github.com/Jon-275/gtm_toolkit/actions/runs/46063101229) · [Removed](https://github.com/Jon-275/gtm_toolkit/actions/runs/46063117000) · [Matrix context](https://github.com/Jon-275/gtm_toolkit/actions/runs/46062989718) |

The audit recorded check conclusions on disposable or previously closed drafts. No merge was attempted with a skipped check as its only evidence. The dedicated drift check stayed independent from label events.

## Follow-up

First, separate label-sensitive size runs from the affected code and changelog checks in dev-loop and datacenter-cloud-model. Preserve the size policy and each required review and model gate while testing the new routing. For each affected context, require a real passing run on the current head and a hosted rehearsal that shows label changes leave a real failure in place. Verify the publisher and the current default-branch push before changing any required context.

In parallel, qualify the datacenter workbook on the available desktop applications. Record unsupported or unavailable platforms as unverified. Use matched scenarios and an independent calculation when a change affects model outputs. Keep the release manifest aligned with the artifacts users actually download.
