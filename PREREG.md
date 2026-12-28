# Pre-registration: the locked test

Written before any sealed outcome was opened. The commit tagged `test-freeze-2` holds this file, the code, and **every forecast** (`forecasts/`).

**Second freeze.** The first freeze (`test-freeze`) was replaced while zero sealed packages had been fetched. Working through examples in the *open* data showed a counting mistake: when work was added later under an existing item code at a new price, its quantity was also counted at the original bid price. One $1.0M bridge job came out at $1.1 billion. Changes, all decided on open data only:
1. Only package lines paid at the low bidder's own unit price count as that item's quantity. The low bidder's re-priced total then equals the dollars TxDOT printed for those lines, within 1% on every open contract.
2. Contracts where less than half the bid was paid at bid prices are excluded: they were cut short or their main items were swapped for new ones.
3. S3 now uses the corrected open-period rate, 11.1%, instead of 12.5%.
The first freeze's outcome rule is still scored, as a sensitivity check.

## Data
- **Test set:** `forecasts/sealed_2021_2022.csv`, 1,202 state-let construction contracts with 2+ bidders, let 7 Jan 2021 to 2 Dec 2022.
- **Still sealed after this test:** `forecasts/sealed_2023_2024.csv`, 1,489 contracts. Forecasts are committed; their packages are not fetched. They are for an independent auditor.
- Unsealing means downloading the estimate packages for the 1,202 test contracts.

## Outcome
Re-price every original bid at the quantities paid at the low bidder's bid price. Lines at a different, later-negotiated price are new work and are ignored, like added items. **Flip = 1** if any rival's total is below the low bidder's. An item without a matching bid quantity counts as unchanged.
Kept only if: the package is for the same contract number; the estimate type is final or supplemental; more than 95% of bid value is matched; at least half the low bid was paid at bid prices. Every exclusion is counted.

## Forecast
`p_flip`: share of 4,000 reruns in which a rival beats the low bidder. Correlation .5, shrinkage 40, nothing fitted.

**What was knowable on bid day.** Each package prints a REPORT DATE, the day that version was generated. In the open data the files appeared on the server a median of 0 days and at most 27 days later (files untouched by a January 2026 server migration). A contract enters the history for a letting only if its report date plus 30 days is on or before that letting. The history uses only contracts let through 2020, so no sealed outcome can enter any forecast: 1,072 finished contracts for the first letting, 2,114 for the last.

## Comparison models
Fitted on 2018-2020 lettings and frozen in `forecasts/simple_models.json`:
gap to the second bid; gap + price disparity; all simple (gap, disparity, bidders, close bidders, size, item count).

## Sensitivity checks, reported but not marks
Including jobs under half built as bid; the first freeze's outcome rule; only contracts where deleted items were under 5% of the bid; outcome without change-order quantities.

## Marks
95% intervals come from 5,000 resamples of whole low-bidder firms.

- **Primary:** AUC of `p_flip` minus AUC of the gap; the interval's lower end is above zero.
- **S1, best simple model:** same, against whichever simple model scores highest on the test set itself.
- **S2, calibration:** expected calibration error over seven fixed bins is at most .04, **and** the average forecast is within 3 points of the flip rate.
- **S3, "one in nine":** the flip rate's 95% interval contains 11.1%, the open-period rate. If not, the hook must change to the measured rate.
- With under 800 usable contracts or under 60 flips the test is inconclusive.

The project passes if the primary mark passes. Secondary marks are reported pass or fail whatever happens.

## Rules
Packages are fetched first, unopened. Then one offline script, `python -m truelow.locked_test`, opens and scores them once. It leaves a start marker, so an interrupted run cannot be repeated unnoticed. No change to definitions, settings or exclusions afterwards. If the code crashes, the fix is logged in RESULT.md. RESULT.md is written whatever the outcome.
A rehearsal of the scoring code ran on open 2019-2020 lettings only.
