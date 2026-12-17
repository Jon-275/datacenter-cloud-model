# v0.6.0 workbook checks

December 17, 2026 · [Walkthrough](../getting-started.md) · [Model methods](../model-methods.md)

Workbook SHA-256 is `077e9febca1bd2cb708f41675e33d03434315b92dcc18495a814c45acf84ae0f`.

## Desktop checks

Excel for Mac 16.118 opened a separate copy of the workbook on Start Here. Full recalculation gave a Base sponsor IRR of 53.91% and peak debt of $2,488.7 million for the self-build example.

Selecting Leased colo and Downside, then entering $6.10 in Inputs!F51, produced an effective rate of $5.185 per chip-hour. The same offer gave a Base sponsor IRR of 84.86% and a Downside IRR of 42.03%. The Downside case required $451.0 million more common equity.

Changing the Custom price multiplier to 0.75 gave a Custom IRR of 32.81%. The active return stayed at 42.03%. A negative price made the active and comparison returns unavailable. Restoring the starting assumptions restored the original return.

The Downside Summary exported from Excel as four portrait Letter pages. The case labels, price, returns and debt coverage matched the generated example for that case.

## Financial checks

The five starting deals and four standard scenarios matched v0.5.0 across 140 Summary values and 800 quarterly debt balances. The workbook audit passed 22 stress cases. Two clean builds on Ubuntu reproduced the workbook, report and five previews.

The walkthrough uses fictional terms. Confirmation of the host's emissions and floor-loading limits remains open in the leased example.
