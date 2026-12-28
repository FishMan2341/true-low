# Research ledger

Everything tried, in order. "Open" = lettings through 2020. AUC .5 is a coin flip.

## Data
- Texas DOT bid tabulations (all bidders, all items) and contractor's estimate packages (final quantities). Only Texas was examined.

## Dead ends
| # | Idea | Test | Result |
|---|---|---|---|
| 1 | Rivals' odd prices reveal item overruns: 18 price features, 4 targets | fit to 2018, test 2019, 49,793 items | gains of .0008 to .0038 AUC over item history. Dead |
| 2 | Same features forecast contract cost growth over 0%, 5%, 10% | 763 contracts let 2019 | no reliable gain. Dead |
| 3 | Token (penny) prices | 2013-2018 | raw link to underruns, about 1% of items. Too rare |
| 4 | Low bidder's tilt against rivals | 2013-2018 | AUC .505 on direction. Dead |
| 5 | Ranking bids at average expected quantities, no simulation | 2017-2019 | about equal to the gap. Dropped |

## The rerun score
- Seven settings compared on 2017H2-2018 lettings only: correlation 0 / .5 / .8, shrinkage 4 / 12 / 40, size-class noise only, family and size only. AUC .818 to .833. Kept correlation .5, shrinkage 40.
- Logistic mixes of the score with simple features: no better than the raw score on 2019.
- 2019 (development): .848 vs .801 for the gap. Lead over the best simple model +.017 [-.006, +.039], not significant.
- 2020 (scored once after freezing by hash): .849 vs .776. Lead +.073 [+.040, +.112].
- Diagnostics after 2020 was seen: closed-form noise score .816, size-class-only simulation .828, full score .851 (2019+2020 together); without change-order quantities .908 vs .828.

Numbers above use the scout's outcome rule, which had the counting mistake described next.

## Changes made for the locked test, before any sealed outcome was opened
- **History date rule tightened.** The scout used contracts *accepted* before the letting. The package actually held was printed a median 217 days after acceptance, so that rule was too generous. Now the printed report date plus 30 days must precede the letting. Re-check on open data: 2018 .830 vs .781, 2019 .848 vs .801, 2020 .848 vs .776. Effectively unchanged.
- Code rewritten as a package; one random seed per contract. It first reproduced the scout's open flip count exactly (357 of 2,836).
- **Counting mistake found and fixed on open data** (after `test-freeze`, before any sealed package was fetched). Quantities added later at a new price were also counted at the bid price: 4,140 items in 899 contracts. Corrected: 337 flips of 2,836. Excluding 81 contracts with under half the bid paid at bid prices: **307 of 2,755 (11.1%)**, not 12.6%. The scout report's "one in eight" and its dollar totals are superseded.
- Corrected open-period scores, rerun vs gap: 2018 .864 vs .804; 2019 .873 vs .819; 2020 .858 vs .768. These years are no longer clean holdouts, since the fix was made after seeing them.
- S3 target changed from 12.5% to 11.1% for the same reason.
- Clustering by low bidder instead of by contract.

## Accidental exposures (all excluded from the sealed set)
- 000202061 (let June 2023): its package was displayed as a format sample before any split existed.
- 000101062 and 000102074: downloaded as samples, not displayed, deleted.
- Eight contracts let after 2020 share a job number with an earlier letting, so their packages were fetched with the open set and parsed. Never scored.

## Known limits
- A flip assumes the same quantities would have been used under another winner.
- New items added after award are ignored; only items in the original bid are re-priced.
- One state. State-let construction only, not maintenance or local lettings.

## Locked test
- 2021-2022 lettings, scored once from `test-freeze-2`: all marks passed. See RESULT.md.
- After it: an item-renumbering backtest and descriptive tables on money and item categories. These changed nothing in the score.

## After the tests (28 December 2026)
Details and effects are in AMENDMENTS.md. None of this changed a forecast.
- A separate audit reproduced the locked flips and ran the frozen code once on 2023-2024: all marks passed.
- Two file-reader faults fixed; all three periods recounted.
- Nine ways of counting final quantities: 2021-2022 flip rate 7.4% to 13.4%.
- One-formula rival (lead divided by item quantity noise, same histories): .867 and .838, against .878 and .854 for the score. Pooled lead of the score +.014 [+.006, +.022].
- The audit also tried boosted trees on 14 features (.856, .831) and several gap variants. None beat the score.
- Browser-sized replay (up to 40 items, 101 history points each): within 3 points of the full model on 12 contracts.
- Missed at first: the 2022 Michigan DOT report, which had already combined item quantity histories with simulation.
