# True Low

On a unit-price road contract, the lowest bid is the lowest at the quantities the owner *estimated*. Contractors are paid for the quantities actually *used*.
True Low re-runs each auction thousands of times at plausible final quantities and reports how often the low bidder stays low.

- What was fixed before looking: [PREREG.md](PREREG.md)
- Every idea tried, failures included: [RESEARCH_LEDGER.md](RESEARCH_LEDGER.md)
- Result of the locked test, run once: [RESULT.md](RESULT.md). It passed: AUC .880 against .810 for the gap to the second bid, 1,031 contracts
- An example, the money, and which items matter: [OPEN_FINDINGS.md](OPEN_FINDINGS.md)
- Data source and terms: [TERMS.md](TERMS.md). Data: Texas Department of Transportation. Not affiliated with or endorsed by TxDOT.

A "flip" means a rival's prices would have cost less at the final quantities. It comes from the luck of quantities and ordinary pricing. It never means that anyone cheated or that the award was wrong.

The idea of simulating quantities to find the likely lowest bidder is not new: see Hyari, Tarawneh and Katkhuda (2016), *Journal of Construction Engineering and Management*. This project adds histories learned from thousands of finished contracts and a test against what happened.

    pip install -e .[dev]
    pytest
