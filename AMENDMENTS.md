# What changed after the tests, and why

28 December 2026. A separate audit in this project (its own parsers and outcome code) reproduced the locked result, ran the sealed 2023-2024 check, and asked for corrections.

**Not changed:** the model, every committed forecast, `results/locked_2021_2022.*`, PREREG.md, the code that ran the test, and the tags. A test in `tests/` checks these files against the tag `test-result`.

| # | Change | Why | Effect |
|---|---|---|---|
| 1 | Headline now says "about one in eight", with "prices held fixed" and the 7.4%-13.4% range beside it | "One in nine" was the open-period rate. The sealed sets give 12.3% | wording |
| 2 | README credits Hyari et al. (2016) and the 2022 Michigan DOT report. The claim that this project "adds histories" is gone | Both already used past quantity changes. The Michigan report was missed | wording |
| 3 | RESULT.md no longer says awards "follow the bid-day total by rule". It says the score is not a finding of unbalancing | TxDOT's design manual says the Commission must reject a materially unbalanced bid | wording |
| 4 | Dollar figures now shown under two rules | The largest 2021-2022 flip ($2.56M, contract 10223004, Walker County) exists only because 9,806 tons of asphalt bought at $551.25, not the bid $525.00, counted as none used | 2021-2022 total falls from $17.5M to $13.6M; largest from $2.56M to $1.52M |
| 5 | Lead example is now Grayson County. Dallas is a labelled extreme | Dallas had the highest forecast of all 2,016 scored open contracts | wording |
| 6 | New file reader, `truelow/packages_fixed.py`, with tests | Two faults, below | table below |
| 7 | Table of nine counting rules, and a one-formula rival | The rate depends on the rule, and a formula with the same histories does nearly as well | `results/definitions.json` |
| 8 | 2023-2024 result added | The audit ran the frozen code on it once | `results/independent_check_2023_2024.*` |

## The two reader faults
1. It required four-digit line numbers, so lines printed as "141" or "583" were skipped.
2. An indented item note that begins "MATERIAL..." or "CHANGE ORDER..." was taken for a section heading, and the rest of the table was not read.

With the fixed reader, line amounts add up to the package's printed item earnings within 0.1% in 99.7% or more of the packages where that figure could be read.

| | As run | Corrected |
|---|---|---|
| 2021-2022: flips / contracts | 133 / 1,031 (12.9%) | 133 / 1,045 (12.7%) |
| Score, gap | .880, .810 | .878, .808 |
| 2023-2024: flips / contracts | 128 / 1,081 (11.8%) | 130 / 1,092 (11.9%) |
| Score, gap | .853, .756 | .854, .754 |
| Lettings to 2020: flips / contracts | 307 / 2,755 (11.1%) | 318 / 2,840 (11.2%) |

Every mark still passes on the corrected figures. They are a correction, not a new test.
The forecasts were not recomputed: the item histories behind them were read with the faulty reader, exactly as frozen.

## Small differences from the audit
Its own code counts 1,046 contracts for 2021-2022 and 320 of 2,841 for the open period, gives $13.5M where this repo gives $13.6M, and scores the one-formula rival .868 where this repo gets .867. The causes were not traced; no conclusion depends on them.

## Decided after seeing the results
The nine rules, the one-formula rival, the low / medium / high cut points (5% and 30%), and the example contracts. Treat them as description, not as tests.
