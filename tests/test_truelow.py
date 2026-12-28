import numpy as np, pandas as pd, pytest
from truelow import bidtabs, packages, rerun, evaluate

TAB = """COUNTY  OLDHAM                                              CONTROL 0090-02-053
TYPE    SEAL COAT                                           DATE    04/08/20                     CONTRACT NUMBER            04203014
                                                   $4,469,165.00  *****ESTIMATE*****
                                       BIDDER 1    $100.00  A CO, INC.
                                       BIDDER 4    $120.00  D CO
T ITM  DES SP            ITEM DESCRIPTION             UNIT      QUANTITY     ENG EST         BIDDER 1       BIDDER 2       BIDDER 3 
   3156006    FOG SEAL (SS-1H OR CSS-1H)              GAL     26,727.000         3.500          4.500          3.000          4.500 
                                                                         BIDDERS 4              6.790                               
  61856002002 TMA (STATIONARY)                        DAY        340.000        300.00        150.000        100.000          0.010 
"""


def test_bidtab_with_continuation_and_codes():
    h, b, it = bidtabs.parse_bidtab(TAB)
    assert h["cn"] == "04203014" and h["job"] == "009002053" and h["est"] == 4469165
    assert b == [(1, 100.0, "A CO, INC."), (4, 120.0, "D CO")]
    assert it[0][0] == "03156006" and it[0][3] == 26727 and it[0][5] == {1: 4.5, 2: 3.0, 3: 4.5, 4: 6.79}
    assert it[1][0] == "61856002" and it[1][5][3] == .01


def test_package_rows():
    w = lambda x, y, t: (x, y, x + 10, y + 8, t)
    p1 = [w(0, 0, "REPORT"), w(20, 0, "DATE:"), w(40, 0, "11/08/25"), w(0, 20, "CONTRACT:"), w(40, 21, "06233431"), w(0, 40, "ESTIMATE"), w(20, 40, "TYPE:"), w(40, 40, "FINL")]
    p2 = [w(0, 0, "CONTRACT"), w(20, 0, "LINE"), w(40, 0, "ITEMS")] + [w(x, 30, t) for x, t in
          [(15, "0065"), (57, "01046017"), (105, "000"), (141, "REMOVING"), (339, "SY"), (405, "30.000"), (489, "582.000"), (585, "9.910"), (659, "1,591.91"), (703, "17,757.30")]]
    h, it = packages.parse_pages([p1, p2])
    assert h == dict(report="11/08/25", cn="06233431", etype="FINL")
    assert it == [("0065", "01046017", "REMOVING", "SY", 30.0, 582.0, 9.91, 1591.91, 17757.3)]


def hist(r):
    return rerun.build_history(pd.DataFrame(dict(code="01000001", unit="SY", val=1000., r=r)))


IT = pd.DataFrame(dict(code=["01000001", "05000001"], unit=["SY", "LS"], qty=[100., 1.], eng=[10., 1000.]))


def test_no_uncertainty_no_flip():
    s = rerun.score(IT, np.array([[10., 12.], [1000., 1000.]]), hist([1.] * 200), "x")
    assert s["p_flip"] == 0 and s["gap"] == pytest.approx(.1)


def test_flip_when_quantity_matters():
    # low bidder is dear on item 1; if item 1 doubles it loses
    P = np.array([[20., 10.], [1000., 2100.]])
    assert rerun.score(IT, P, hist([4.] * 500), "x")["p_flip"] > .85
    assert rerun.score(IT, P, hist([1.] * 500), "x")["p_flip"] < .1
    o = rerun.outcome(IT, P, [2.0, 1.0])
    assert o["flip"] == 1 and o["excess"] == 5000 - 4100
    assert rerun.outcome(IT, P, [1.0, np.nan])["flip"] == 0
    assert rerun.outcome(IT, P, [0, 0]) is None


def test_bidder_order_and_seed_do_not_matter():
    P = np.array([[20., 10.], [1000., 2050.]]); h = hist(np.linspace(0, 3, 300))
    a = rerun.score(IT, P, h, "x"); b = rerun.score(IT, P[:, ::-1], h, "x")
    assert a == b and a == rerun.score(IT, P, h, "x")


def test_auc_ci_ece():
    y = np.array([0, 0, 1, 1]); assert evaluate.auc(y, [1, 2, 3, 4]) == 1 and evaluate.auc(y, [1, 1, 1, 1]) == .5
    p = np.r_[np.full(100, .25), np.full(100, .0)]; yy = np.r_[np.tile([1, 0, 0, 0], 25), np.zeros(100)]
    assert evaluate.ece(yy, p) == pytest.approx(0)
    b = evaluate.cluster_boot([1, 1, 2, 2], lambda k: len(k), n=20); assert set(b) == {4}


def test_renegotiated_lines_are_not_counted_at_bid_price():
    from truelow import pipeline
    paid = pd.DataFrame([("j", "a", 7000., 1., 0., 1., 7000.), ("j", "a", 50., 0., 1., 1., 50.), ("j", "a", 7000., 0., .5, .5, 3500.)], columns="job code p bq co pq amt".split())
    low = pd.DataFrame(dict(cn=["c"], job=["j"], code=["a"], low_price=[7000.]))
    g = pipeline.at_bid_price(paid, low).iloc[0]
    assert (g.bq, g.co, g.pq, g.amt) == (1, .5, 1.5, 10500)
    assert pipeline.at_bid_price(paid, low, all_lines=True).iloc[0].pq == 2.5
