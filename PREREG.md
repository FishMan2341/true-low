# Pre-registration: the locked test

Written before any sealed outcome was opened. The commit tagged `test-freeze` holds this file, the code, and **every forecast** (`forecasts/`).

## Data
- **Test set:** `forecasts/sealed_2021_2022.csv`, 1,202 state-let construction contracts with 2+ bidders, let 7 Jan 2021 to 2 Dec 2022.
- **Still sealed after this test:** `forecasts/sealed_2023_2024.csv`, 1,489 contracts. Forecasts are committed; their packages are not fetched. They are for an independent auditor.
- Unsealing means downloading the estimate packages for the 1,202 test contracts.

## Outcome
Re-price every original bid at the paid quantities. **Flip = 1** if any rival's total is below the low bidder's. An item without a matching bid quantity counts as unchanged.
Kept only if: the package is for the same contract number; the estimate type is final or supplemental; more than 95% of bid value is matched; the low bidder's total at paid quantities is above zero. Every exclusion is counted.

## Forecast
`p_flip`: share of 4,000 reruns in which a rival beats the low bidder. Correlation .5, shrinkage 40, nothing fitted.

**What was knowable on bid day.** Each package prints a REPORT DATE, the day that version was generated. In the open data the files appeared on the server a median of 0 days and at most 27 days later (files untouched by a January 2026 server migration). A contract enters the history for a letting only if its report date plus 30 days is on or before that letting. The history uses only contracts let through 2020, so no sealed outcome can enter any forecast: 1,122 finished contracts for the first letting, 2,190 for the last.

## Comparison models
Fitted on 2018-2020 lettings and frozen in `forecasts/simple_models.json`:
gap to the second bid; gap + price disparity; all simple (gap, disparity, bidders, close bidders, size, item count).

## Marks
95% intervals come from 5,000 resamples of whole low-bidder firms.

- **Primary:** AUC of `p_flip` minus AUC of the gap; the interval's lower end is above zero.
- **S1, best simple model:** same, against whichever simple model scores highest on the test set itself.
- **S2, calibration:** expected calibration error over seven fixed bins is at most .04, **and** the average forecast is within 3 points of the flip rate.
- **S3, "one in eight":** the flip rate's 95% interval contains 12.5%. If not, the hook must change to the measured rate.
- With under 800 usable contracts or under 60 flips the test is inconclusive.

The project passes if the primary mark passes. Secondary marks are reported pass or fail whatever happens.

## Rules
Score once, with `python -m truelow.locked_test`. No change to definitions, settings or exclusions afterwards. If the code crashes, the fix is logged in RESULT.md. RESULT.md is written whatever the outcome.
A rehearsal of the scoring code ran on open 2020 lettings only.
