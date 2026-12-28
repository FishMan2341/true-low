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


def test_fixed_reader_keeps_short_line_numbers_and_ignores_notes():
    from truelow import packages_fixed
    w = lambda x, y, t: (x, y, x + 10, y + 8, t)
    row = lambda y, line, code, paid: [w(x, y, t) for x, t in [(16, line), (57, code), (141, "HMA"), (339, "TON"), (405, "50.000"), (489, "0.000"), (585, "10.000"), (659, paid), (703, "500.00")]]
    page = [w(16, 0, "CONTRACT"), w(40, 0, "LINE"), w(60, 0, "ITEMS")] + row(20, "0065", "03406106", "10.00") + [w(166, 40, "MATERIAL"), w(190, 40, "ON"), w(200, 40, "HAND")] \
        + row(60, "141", "03406107", "20.00") + [w(166, 80, "CHANGE"), w(190, 80, "ORDER"), w(210, 80, "003")] + row(100, "0070", "03406108", "30.00") \
        + [w(16, 120, "WORK"), w(40, 120, "PERFORMED"), w(80, 120, "THIS"), w(100, 120, "PERIOD")] + row(140, "0075", "03406109", "40.00")
    got = lambda m: [(i[0], i[7]) for i in m.parse_pages([page])[1]]
    assert got(packages) == [("0065", 10.0)]  # the reader used in the locked test, faults and all
    assert got(packages_fixed) == [("0065", 10.0), ("141", 20.0), ("0070", 30.0)]


def test_other_price_lines_and_definitions():
    from truelow import corrected
    it = pd.DataFrame(dict(cn="c", job="j", code=["01000001", "01680002"], unit=["SY", "MG"], qty=[100., 10.], low_price=[10., 5.], co=[-100., 0.], r=[0., 3.], r_no_co=[1., 3.]))
    paid = pd.DataFrame([("j", "01000001", 10., 100., -100., 0.), ("j", "01000001", 11., 0., 80., 80.), ("j", "01680002", 50., 0., 1., 1.), ("j", "01680002", 5., 10., 0., 30.)], columns="job code p bq co pq".split())
    d = {k: v.round(3).tolist() for k, v in corrected.definitions(it, paid).items()}
    assert d["Also count the same item bought at a renegotiated price"] == [.8, 3]
    assert d["Count every line under the item code, at any price"] == [.8, 3.1]
    assert d["Items deleted by change order stay at the planned quantity"] == [1, 3] and d["No item may halve or double"] == [.5, 2]
    assert d["Leave out watering, erosion control and crash trucks"] == [0, 1]


def test_one_formula_orders_a_safe_lead_above_a_risky_one():
    from truelow import corrected
    I = pd.DataFrame(dict(cn=["a", "a", "b", "b"], code=["01000001", "05000001"] * 2, unit=["SY", "LS"] * 2, qty=[100., 1.] * 2, eng=[10., 1000.] * 2))
    C = pd.DataFrame(dict(cn=["a", "b"], date=pd.Timestamp("2021-01-05")))
    M = {"a": pd.DataFrame({1: [10., 1000.], 2: [10.1, 1500.]}, index=["01000001", "05000001"]), "b": pd.DataFrame({1: [20., 1000.], 2: [10., 2050.]}, index=["01000001", "05000001"])}
    H = pd.DataFrame(dict(code="01000001", unit="SY", val=1000., r=np.linspace(0, 2, 200), known=pd.Timestamp("2020-01-01")))
    H = pd.concat([H, H.assign(code="05000001", unit="LS", r=np.linspace(.99, 1.01, 200))])
    z = corrected.noise_ratio(["a", "b"], C, I, M, H)
    assert z["a"] > 5 > z["b"] > 0


def test_web_files_agree_with_results():
    import json, pathlib
    J = lambda p: json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    r, a, m, d = (J(f"web/{n}.json") for n in ("results", "auctions", "money", "december_2026"))
    for t, n in zip(r["tests"], ("2021_2022", "2023_2024")):
        c = J(f"results/corrected_{n}.json"); assert (t["corrected"]["contracts"], t["corrected"]["flips"]) == (c["n"], c["flips"])
        assert sum(b["n"] for b in t["corrected"]["bins"]) == c["n"]
    assert r["tests"][0]["as_run"]["flips"] == J("results/locked_2021_2022.json")["flips"] == 133
    assert sum(g["flips"] for g in r["pooled"]["groups"]) == r["headline"]["flips"]
    assert all(sum(s["dollars"]) == s["flips"] == len(s["flips_list"]) for s in m["sets"]) and len(d["contracts"]) == 45
    for x in a["auctions"]:
        t = [b["rest_final"] + sum(i["final"] * i["prices"][j] for i in x["items"]) for j, b in enumerate(x["bidders"])]
        assert np.allclose(t, [b["final"] for b in x["bidders"]], rtol=1e-5, atol=2) and (min(t[1:]) < t[0]) == x["flipped"]


def test_locked_files_are_untouched():
    want = ["forecasts/sealed_2021_2022.csv", "forecasts/sealed_2023_2024.csv"]
    import subprocess
    for f in want + ["forecasts/simple_models.json", "results/locked_2021_2022.json", "results/locked_2021_2022.csv", "truelow/packages.py", "truelow/rerun.py", "truelow/pipeline.py", "truelow/evaluate.py", "truelow/locked_test.py", "PREREG.md"]:
        tag = "test-result"
        old = subprocess.run(["git", "rev-parse", f"{tag}:{f}"], capture_output=True, text=True)
        if old.returncode:
            pytest.skip("tags not present in this checkout")
        assert subprocess.run(["git", "hash-object", f], capture_output=True, text=True).stdout == old.stdout, f
