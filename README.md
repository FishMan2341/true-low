# True Low

**The cheapest road bid doesn't always stay the cheapest.**

![A huge concrete pillar for a new highway stands alone beside houses. The words next to it say: The cheapest road bid doesn't always stay the cheapest.](site/share.png)

Texas gives each road job to the builder with the lowest total. Builders put a price on each part, but the amounts change once work starts. We kept every price and used the real amounts, and in about 1 in 8 finished jobs the winner was no longer the cheapest. This does not mean Texas chose wrong: on bid day nobody knew the real amounts, and the other builder might have done the job differently.

**[See the short version](https://fishman2341.github.io/true-low/)** or [all the details](https://fishman2341.github.io/true-low/details/).

## The finding in full

**In about one in eight finished Texas highway contracts, the winning bid would not have ranked lowest if every bidder's submitted prices were applied to the quantities later paid.**

That is 263 of 2,137 finished contracts let in 2021-2024 (12.3%, range 10.8% to 14.0%), with every bidder's prices held fixed. The rate depends on how final quantities are counted: for the 2021-2022 contracts it is 12.7% under the rule used here and runs from **7.4% to 13.4%** under other reasonable rules.

## The idea in one example
Road contracts are won on unit prices. The state estimates how much of each item it will need, multiplies by each bidder's prices, and the lowest total wins. The state then pays for what is actually used.

*Bridge maintenance, Grayson County, Texas, let 5 December 2023 (contract 12233023).*

- The low bid was $851,850 and the runner-up bid $865,650, a gap of $13,800.
- The plan called for 13 replacement bearing pads. The low bidder asked $10,000 each, the runner-up $13,000.
- Texas paid for only five of the pads, so the low bidder's $3,000 advantage on each of the other eight, $24,000 in all, went away. Two smaller changes gave back $2,150. At the quantities paid, the low bidder's prices come to $820,250 and the runner-up's to $812,200.

The difference is $8,050, about 1% of the job. The bid-day score gave this contract a 21% chance of flipping. It was picked after the tests because it is easy to follow.

## What the project does
1. **Measures** how often the order changes ("a flip") across thousands of finished contracts.
2. **Forecasts** it once bids are open: re-run each auction 4,000 times at quantities drawn from what happened to the same items on earlier jobs, and count how often the low bidder loses the lead. The score needs every bidder's prices, so it cannot be known before bids open.
3. **Tests** the forecast on contracts whose outcomes were still sealed when the forecasts were committed.

## Results
AUC: pick one contract that flipped and one that did not; how often does the score rank the flipped one higher? 50% is a coin toss.

| | Lettings 2021-2022 | Lettings 2023-2024 |
|---|---|---|
| Who ran it, once, on frozen code | the locked script | a separate audit in this project |
| Contracts scored / flips | 1,031 / 133 | 1,081 / 128 |
| **Rerun score** | **.880** | **.853** |
| Gap to the second bid | .810 | .756 |
| Lead over the gap | +.070 [+.040, +.101] | +.097 [+.066, +.130] |
| Best simple model | .843 | .823 |
| Lead over it | +.037 [+.017, +.058] | +.031 [+.013, +.049] |
| Average forecast / what happened | 13.7% / 12.9% | 13.7% / 11.8% |

Both passed every mark in [PREREG.md](PREREG.md). Brackets are 95% ranges from resampling low-bidder firms.
After the tests, two faults in the file reader were fixed. The corrected counts are 133 of 1,045 and 130 of 1,092, with scores of .878 and .854; the headline uses these. See [AMENDMENTS.md](AMENDMENTS.md).

**A simple formula does nearly as well.** Take the low bidder's lead and divide it by the usual quantity noise of the items on which the prices differ. No simulation. On 2021-2022 it scores .867 of the full model's .878, and on 2023-2024 .838 against .854. The full model's edge over it is small but holds up: +.014 across both sets, range +.006 to +.022. Most of the value is in the item histories, not in the simulation.

**The forecast is right on average, less so in the middle.** Forecasts between 10% and 30% came true less often than they said.

| Bid-day group | Contracts | Average forecast | Flipped |
|---|---|---|---|
| Low (up to 5%) | 992 | 1.1% | 1.6% |
| Medium (5-30%) | 787 | 15.3% | 10.8% |
| High (over 30%) | 358 | 45.3% | 45.3% |

**The money is modest.** The median difference in a flip is about $42,000 to $50,000, or 2% to 3% of the job. All flips together are about 0.3% of the dollars.

## The rate under other ways of counting
| How final quantities are counted | To 2020 | 2021-22 | 2023-24 |
|---|---|---|---|
| **Quantity paid at the bid price (used here)** | 11.2% | **12.7%** | 11.9% |
| Also the same item bought at a renegotiated price | 11.0% | 12.5% | 11.7% |
| Every line under the item code, at any price | 12.0% | 13.4% | 12.0% |
| Lump-sum items unchanged | 11.2% | 12.5% | 11.8% |
| Items deleted by change order unchanged | 9.1% | 11.1% | 10.1% |
| Watering, erosion control and crash trucks left out | 9.5% | 10.8% | 10.2% |
| All change-order quantities removed | 7.6% | 9.7% | 8.4% |
| Items never paid at the bid price unchanged | 7.2% | 8.2% | 7.3% |
| No item may halve or double | 6.8% | 7.4% | 6.9% |

The score's lead over the gap is significant under all nine rules for 2023-2024 and under eight for 2021-2022; with watering, erosion control and crash trucks left out, that range touches zero. Its lead over the best simple model is less firm: not significant under two rules for 2021-2022 and three for 2023-2024. All figures: `results/definitions.json`.

## What this does not show
- **Not that another bidder would have cost less.** Prices are held fixed, and the same quantities are assumed under any winner. A different quantity list would have drawn different bids.
- **Not improper bidding, an unbalanced bid, or a wrong award.** A flip is luck of quantities and ordinary pricing. TxDOT reviews bids itself and must reject one it finds materially unbalanced. This score is not such a finding.
- **Not every contract.** Only finished, state-let Texas construction contracts with two or more bidders. For 2023-2024 lettings 77% were finished when checked, and the unfinished ones are larger (median low bid $9.6M against $2.4M). Weighting for size moves that rate from 11.9% to 11.2% (the audit's figure).
- Items added after the award are left out of every bidder's total.

## Earlier work
Using past quantity changes and simulation to question who is really lowest is not my idea.
- **Hyari, Tarawneh and Katkhuda (2016)**, *Journal of Construction Engineering and Management*: uses past deviations from estimated quantities to assess each bidder's likelihood of being the truly lowest, with a California example. I have read only the abstract.
- **Liu, Kwigizile and Huang (2022)**, [*Competitive Bidding in Construction Contracting*](https://www.michigan.gov/mdot/-/media/Project/Websites/MDOT/Programs/Research-Administration/Final-Reports/SPR-1717-Report.pdf), Michigan DOT report SPR-1717, section 4.1.2: fits a distribution to each item's past quantity changes, simulates a new bid's quantities (for example 500 times), and re-ranks bidders by their mean and median simulated totals. If the original low bid is no longer lowest, their tool marks it materially unbalanced. I found no check against later outcomes in the report.

What this project adds: a measured rate over thousands of finished contracts, and two sealed tests of the forecast. I found no published test of such a forecast at this scale; I may have missed one.

## Files
| | |
|---|---|
| [PREREG.md](PREREG.md) | what was fixed before the outcomes were opened |
| [RESULT.md](RESULT.md) | the locked test, run once |
| [AMENDMENTS.md](AMENDMENTS.md) | what changed after the tests, and why |
| [OPEN_FINDINGS.md](OPEN_FINDINGS.md) | the money, which items matter, recent lettings |
| [RESEARCH_LEDGER.md](RESEARCH_LEDGER.md) | everything tried, dead ends included |
| [TERMS.md](TERMS.md) | data source and what may be published |
| `forecasts/`, `results/` | committed forecasts; locked, audited and corrected results |
| `truelow/` | the code. `rerun.py` is the score; `corrected.py` holds everything added after the tests |
| `web/` | website data, a browser-sized replay, and [web/DATA.md](web/DATA.md) |
| `site/`, `sitegen/` | the website (short page and `details/`), and the scripts that build it from `web/*.json` and check every number on it. Photo: [site/img/SOURCE.md](site/img/SOURCE.md) |

Tags: `test-freeze-2` (code and forecasts before the test) and `test-result` (the locked result). `test-freeze` is an earlier freeze, replaced before any sealed file was fetched.

## Run it
    pip install -e .[dev]
    pytest
    node web/check.mjs
    python -m http.server --directory site    # the website, at localhost:8000

The tests and the web check need nothing else. Rebuilding results needs TxDOT's files, which are not re-hosted: `truelow/fetch.py` downloads them politely.

Data: Texas Department of Transportation, retrieved 28 December 2026. Not affiliated with or endorsed by TxDOT. Code: MIT.
