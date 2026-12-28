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
- Diagnostics after 2020 was seen: closed-form noise score .816, size-class-only simulation .828, full score .851 (2019+2020 together); without change-order quantities .908 vs .828. Fits to description or family codes were not tuned.

## Changes made for the locked test, before any sealed outcome was opened
- **History date rule tightened.** The scout used contracts *accepted* before the letting. The package actually held was printed a median 217 days after acceptance, so that rule was too generous. Now the printed report date plus 30 days must precede the letting. Re-check on open data: 2018 .830 vs .781, 2019 .848 vs .801, 2020 .848 vs .776. Effectively unchanged.
- Code rewritten as a package; one random seed per contract. It reproduces the open flip count exactly (357 of 2,836).
- Clustering by low bidder instead of by contract.

## Accidental exposures (all excluded from the sealed set)
- 000202061 (let June 2023): its package was displayed as a format sample before any split existed.
- 000101062 and 000102074: downloaded as samples, not displayed, deleted.
- Eight contracts let after 2020 share a job number with an earlier letting, so their packages were fetched with the open set and parsed. Never scored.

## Known limits
- A flip assumes the same quantities would have been used under another winner.
- New items added after award are ignored; only items in the original bid are re-priced.
- One state. State-let construction only, not maintenance or local lettings.
