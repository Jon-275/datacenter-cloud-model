# 0008. Workbook build time

## Decision

Record clean build and verification times for diagnosis. Elapsed time alone cannot block a release.

## Why

A clean build generates the entire workbook and checks every formula. Analysts edit an existing workbook. Measure Excel responsiveness separately.

## How to apply

Report timing when assessing performance. Preserve calculation checks, matching rebuilds, privacy checks, atomic file replacement and release checksums. Investigate slow jobs without a fixed build duration threshold.

## Scope

This applies to the council's review of workbook generation, verification and packaging. CI job timeouts remain in place. Revisit if build cost or delays disrupt releases.

## Date and source

December 17, 2026. The owner approved retiring the five-second requirement during the v0.6 release review.
