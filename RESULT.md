# Result of the locked test: passed, all marks

> Figures below are as run on 28 December 2026. Notes marked **Corrected** were added later the same day; see [AMENDMENTS.md](AMENDMENTS.md).

Run once on 28 December 2026, offline, from the code and forecasts tagged `test-freeze-2`. The run completed; nothing was repeated or changed. The 1,187 packages were downloaded first, unopened (hashes in `results/packages_2021_2022_manifest.json`).
1,031 contracts, 133 flips, 240 low-bidder firms.

| Mark | Needed | Result | |
|---|---|---|---|
| **Primary: beats the gap to the second bid** | lead's interval above 0 | AUC .880 vs .810, lead **+.070 [+.040, +.101]** | **PASS** |
| S1: beats the best simple model (gap + price disparity) | lead's interval above 0 | .880 vs .843, lead +.037 [+.017, +.058] | PASS |
| S2: calibration | error at most .04; average within 3 points | error .032; said 13.7%, got 12.9% | PASS |
| S3: "one in nine" | interval contains 11.1% | 12.9% [10.6%, 15.3%] | PASS |

AUC here: pick one contract that flipped and one that did not; the score ranks the flipped one higher 88 times in 100. The gap alone manages 81.

## Read the calibration with care
It passes on average, not bin by bin.

| Said | Contracts | Average said | Happened |
|---|---|---|---|
| up to 2% | 356 | 0.4% | 0.6% |
| 2-5% | 123 | 3.5% | 4.1% |
| 5-10% | 116 | 7.3% | 7.8% |
| 10-20% | 159 | 14.7% | 8.8% |
| 20-30% | 104 | 24.6% | 13.5% |
| 30-40% | 71 | 34.4% | 35.2% |
| over 40% | 102 | 53.0% | 62.7% |

## Who was left out
1,202 forecasts: 1,031 scored; 76 not final yet; 39 with under half the bid paid at bid prices; 35 with under 95% of bid value matched; 20 where the file belongs to another letting of the same job; 1 with no package. Jobs not yet final are probably the larger, longer ones.

## Sensitivity checks
| Check | n | Rerun vs gap | Lead over gap | Lead over best simple |
|---|---|---|---|---|
| Including jobs under half built as bid | 1,061 | .859 vs .797 | [+.032, +.092] | [+.011, +.056] |
| First freeze's outcome rule | 1,061 | .859 vs .792 | [+.038, +.097] | [+.010, +.054] |
| Deleted items under 5% of the bid | 828 | .897 vs .811 | [+.049, +.122] | [+.016, +.063] |
| Outcome without change-order quantities | 1,031 | .912 vs .838 | not computed | not computed |

By year: 2021 .856 vs .801 (609 contracts); 2022 .914 vs .822 (422).

## Money is modest
In the 133 flips the median excess was $53k, or 2.3%. All flips together: $17.5M on $4.84B paid at bid prices (0.36%).

**Corrected:** $2.56M of that is one contract (10223004) where 9,806 tons of asphalt, bought at $551.25 instead of the bid $525.00, counted as none used. Counting the same item at a renegotiated price removes that flip and lowers the total to $13.6M (0.26%), the median to $42k.

## What this does not show
- That another bidder would have built the job for less. It assumes the same quantities under any winner.
- That anyone bid improperly or that an award was wrong. **Corrected:** an earlier version said awards follow the bid-day total by rule. TxDOT's design manual says the Commission must reject a materially unbalanced bid. This score is not a finding that any bid was unbalanced.
- That the rate is exactly 12.9%. It runs from 7.4% to 13.4% depending on how final quantities are counted ([README](README.md)).
- Anything outside Texas state-let construction contracts.

**Corrected:** the 2023-2024 lettings are no longer sealed. A separate audit in this project ran this same frozen code on them once: 1,081 contracts, 128 flips, .853 against .756, every mark passed. 77% of those contracts were finished.
