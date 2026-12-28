# Website data

Built by `python -m truelow.web_export` from the committed forecasts and corrected outcomes. Checked by `node web/check.mjs` and `pytest`.

**Source:** Texas Department of Transportation (TxDOT), retrieved 28 December 2026: bid tabulations, contractor's estimate packages, and the open-data set `de7b-7dna` on data.texas.gov for December 2026.
**Terms:** public contract facts, credited to TxDOT. No open licence is stated, so do not re-host the PDFs or bulk price tables, use the logo, or imply endorsement. More in [TERMS.md](../TERMS.md).

## Say this on the page
- Prices are held fixed. The 2021-2022 rate runs from 7.4% to 13.4% depending on how final quantities are counted.
- A flip is luck of quantities and ordinary pricing. It is not evidence of improper bidding, an unbalanced bid, or a wrong award. Very low unit prices are common and can have ordinary reasons; do not single out a company.
- The score is worked out after bids open.

## `auctions.json`: 12 auctions to replay
Chosen by hand after the tests, for variety. **7 of the 12 flipped; in reality about one in eight does.** Say so. Contract 07203017 (Dallas) has `extreme: true` and must be labelled as an extreme.

| Field | Meaning |
|---|---|
| `contract`, `project`, `county`, `work`, `let` | TxDOT contract number, project number, county, type of work, bid date |
| `set` | `2021_2022` or `2023_2024` (sealed tests), or `open_to_2020` |
| `note` | one plain line about why it is here |
| `flip_chance`, `group` | the full model's bid-day flip chance (0 to 1), and its group |
| `flipped` | whether a rival came out below the low bidder at the final quantities |
| `difference` | low bidder's final total minus the lowest rival's, in dollars. Negative means the low bid held |
| `bidders_in_contract`, `items_in_contract` | full counts. At most 7 bidders and 40 items are listed |
| `items_without_a_final_quantity` | items treated as unchanged because no final quantity matched (0 for all 12) |
| `history_contracts` | finished contracts the model could learn from on that date |
| `bidders[]` | first is the low bidder. `rank` on bid day, `name`, `bid`, `final`. `rest_planned`, `rest_expected`, `rest_final`: the sum of all unlisted items at planned, average and final quantities |
| `items[]` | `code`, `name`, `unit`, `family` (first four digits), `planned`, `final`, `changed_by_order` (change-order quantity), `estimate_price` (state's estimate), `prices` (same order as `bidders`) |
| `items[].past_jobs_same_item`, `past_jobs_same_family` | how many past jobs had this item, and any item of its family |
| `items[].history` | 101 evenly spaced points, low to high, of final quantity divided by planned quantity on past jobs. 1 means as planned, 0 means none used. Capped at 5 |

`final` counts quantity paid at the low bidder's bid price only.

**Replay:** `web/replay.mjs` has `drawQuantities`, `totals` and `flipChance`. For each family draw one normal number, mix it half and half with a fresh one per item (correlation .5), turn that into a position from 0 to 100, and read the ratio from `history`. The 12 contracts land within 3 points of the full model over five seeds of 4,000 replays. The worst miss is 2.8 points.

## `results.json`
| Field | Meaning |
|---|---|
| `headline` | the sentence, its condition, 263 of 2,137 contracts, and the 95% range |
| `tests[]` | one entry per sealed test. `as_run` is the frozen result, `corrected` is after the file-reader fix. **Quote `as_run` for "the test passed" and `corrected` for rates** |
| `tests[].finished_share`, `finished_share_by_half_year` | share of forecast contracts finished when checked |
| `.auc` | `rerun` (the score), `gap`, `gap_and_disparity`, `all_simple` |
| `.lead_over_gap_range`, `.lead_over_best_simple_range` | 95% ranges |
| `.bins[]` | calibration: `n` contracts, `said` (average forecast), `got` (share that flipped) |
| `.left_out` | contracts not scored, by reason |
| `.one_formula` | the lead divided by the usual quantity noise of its items |
| `pooled` | both sets together: `auc`, `lead_of_rerun_ci`, `bins`, and `groups` (low, medium, high) with `said`, `happened`, `happened_range` |
| `definitions[]` | nine counting rules. `sets` holds `open-to-2020` (rates only), `2021-2022`, `2023-2024`. Dollars are left out for "every line at any price", where they mean nothing |

## `money.json`
Two counting rules for each sealed set. **Use the second rule for dollars**; `note` explains the $2.56M contract.
`dollars` counts flips between neighbouring `dollar_edges`; `percent` does the same with `percent_edges` (difference as a percent of the lowest final total). `flips_list` holds `[contract, dollars, percent]`. Also `total`, `share_of_dollars_paid`, `median`, `median_percent`, `quarter_points` (25th, 75th and 90th percentiles), `largest`, and counts `under_10k`, `over_100k`, `over_1m`, `over_1_percent_of_job`.

## `december_2026.json`: 45 construction jobs let 1-2 December 2026
**Shown as groups, not percentages.** Forecasts between 10% and 30% ran too high in both tests, and TxDOT renumbered its items in late 2024, so most of these jobs lean on item families instead of exact items. The cut points were chosen after the tests.

| Group | Forecast | Past contracts | Flipped |
|---|---|---|---|
| low | up to 5% | 992 | 1.6% |
| medium | 5% to 30% | 787 | 10.8% |
| high | over 30% | 358 | 45.3% |

`contracts[]`: `project`, `let`, `county`, `work`, `bidders`, `items`, `low_bid`, `gap_percent` (to the second bid), `group`, `history_share` (share of the job's estimated dollars in item families with a past; one job is at 51%), `prices_rebuild_totals` (false for two jobs whose item prices do not add up to the published totals within 0.1%).
`not_scored[]`: two jobs with one bidder.
Company names are left out on purpose: these jobs are new, a bid is not an award, and outcomes take years. Histories stop at lettings through 2020, as frozen.
