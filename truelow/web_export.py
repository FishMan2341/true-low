"""Writes web/*.json from committed forecasts and corrected outcomes. Fields are explained in web/DATA.md.
Usage: python -m truelow.web_export   (needs the local data/ folder)"""
import json
import pathlib
import re

import numpy as np
import pandas as pd

from . import corrected as cx, evaluate as ev, pipeline as pl, rerun

WEB, DATA, RES = pathlib.Path("web"), pathlib.Path("data"), pathlib.Path("results")
RULE = "Quantity paid at the bid price (the rule used in the tests)"
RULE2 = "Also count the same item bought at a renegotiated price"
GROUPS = [("low", 0, .05), ("medium", .05, .30), ("high", .30, 1.0)]
PICKS = [  # chosen by hand for variety, after the tests
    ("12233023", "t2", "Lead example. A small bridge job decided by eight bearing pads that were never needed."),
    ("11243212", "t2", "One small paving item, priced at $1,125 against $450, grew by half."),
    ("08213221", "t1", "A tight gap that was safe: few items, and their quantities rarely move."),
    ("03243033", "t2", "A wide gap. The low bid stayed low in every replay."),
    ("09213027", "t1", "About one replay in four flipped. The real job did not."),
    ("08243240", "t2", "A near tie. The replays favored a flip and one happened."),
    ("06243035", "t2", "The bid that came out lowest was not the runner-up."),
    ("10213212", "t1", "Two replays in three flipped. The real job did not."),
    ("02213036", "t1", "A surprise: a 28% gap, one replay in eight flipped, and so did the real job."),
    ("08223205", "t1", "A $49 million bridge with a gap of 0.1%. It held."),
    ("01233202", "t2", "The largest dollar difference among the 2023-2024 flips."),
    ("07203017", "open", "Labelled extreme: the highest flip chance of all 2,016 scored contracts let 2018-2020. Not typical. None of the planned "
                         "plant watering was paid at the bid price; 183 units were bought later at a new price of $3.29, which this rule leaves out."),
]


def r2(x, k=2):
    return round(float(x), k)


def dump(name, obj):
    s = json.dumps(obj, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    assert len(s) < 1.5e6
    (WEB / name).write_text(s, encoding="utf-8"); print(name, f"{len(s) / 1024:.0f} KB")


def group_of(p):
    return next(n for n, a, b in GROUPS if p <= b)


def history():
    return pl.history_items(*(pd.read_parquet(DATA / f"open_{k}.parquet") for k in ("it", "c")), let_through=pl.OPEN_END)


def auctions(H):
    C, I, P, B = (pd.read_parquet(DATA / f"{n}.parquet") for n in ("contracts", "items", "prices", "bidders"))
    P["price"] = P.price.astype(float)
    F = pd.concat([pd.read_csv(f, dtype={"cn": str}) for f in cx.FORECASTS.values()] + [pd.read_parquet(DATA / "open_scored.parquet")]).set_index("cn").p_flip
    out = []
    for cn, nm, note in PICKS:
        c = C[C.cn == cn].iloc[0]; it = pd.read_parquet(DATA / f"fixed_{nm}_it.parquet"); it = it[it.cn == cn].set_index("code")
        i = I[I.cn == cn].set_index("code"); m = P[P.cn == cn].pivot_table(index="code", columns="bidder", values="price").reindex(i.index)
        V = m.mul(i.qty, axis=0); m, V = m[V.sum().sort_values(kind="stable").index], V[V.sum().sort_values(kind="stable").index]
        hist = rerun.build_history(H[H.known <= c.date]); ratio = it.r.reindex(i.index); rr = ratio.fillna(1.)
        sz = rerun.size_class(i.qty * i.eng); mix = {k: rerun.mixture(k, u, s, hist) for k, u, s in zip(i.index, i.unit, sz)}
        grid = {}
        for k, (x, w) in mix.items():
            q = np.cumsum(w); grid[k] = x[np.minimum(np.searchsorted(q, (np.arange(101) + .5) / 101 * q[-1]), len(x) - 1)]
        mean = pd.Series({k: (x * w).sum() / w.sum() for k, (x, w) in mix.items()}); sd = pd.Series({k: g.std() for k, g in grid.items()})
        fin, exp = V.mul(rr, axis=0).sum(), V.mul(mean, axis=0)
        rivals = [b for b in V.columns if b != V.columns[0]]
        show = [V.columns[0]] + sorted(set(rivals[:5]) | {fin.idxmin()} - {V.columns[0]}, key=list(V.columns).index)
        # items ranked by how much their usual noise moves the gap to the nearest rivals, or by what they really did
        D = V[show[1:4]].sub(V[show[0]], axis=0).abs().max(axis=1)
        order = (D * sd).sort_values(ascending=False).index; moved = (V[show[0]] - V[fin.drop(show[0]).idxmin()]).mul(rr - 1).abs().sort_values(ascending=False).index[:3]
        keep = list(dict.fromkeys(list(moved) + list(order)))[:40]; keep = [k for k in keep if D[k] > 0 or k in moved]
        rest = [k for k in i.index if k not in keep]
        name = B[B.cn == cn].set_index("bidder").name
        out.append(dict(
            contract=cn, project=c.job, county=c.county.title(), work=c.type.capitalize(), let=str(c.date.date()), set=cx.NAMES[nm], note=note, extreme=nm == "open",
            flip_chance=r2(F[cn], 4), group=group_of(F[cn]), flipped=bool(fin.min() < fin[show[0]]), difference=r2(fin[show[0]] - fin.drop(show[0]).min()),
            bidders_in_contract=int(V.shape[1]), items_in_contract=len(i), items_without_a_final_quantity=int(ratio.isna().sum()), history_contracts=int(H[H.known <= c.date].cn.nunique()),
            bidders=[dict(rank=list(V.columns).index(b) + 1, name=name[b], bid=r2(V[b].sum()), final=r2(fin[b]), rest_planned=r2(V.loc[rest, b].sum()),
                          rest_expected=r2(exp.loc[rest, b].sum()), rest_final=r2(V.loc[rest, b].mul(rr[rest]).sum())) for b in show],
            items=[dict(code=k, name=i.desc[k], unit=i.unit[k], family=k[:4], planned=r2(i.qty[k], 3), final=r2(rr[k] * i.qty[k], 3), changed_by_order=r2(np.nan_to_num(it.co.get(k, 0)), 3),
                        estimate_price=r2(i.eng[k], 4), prices=[r2(x, 4) for x in m.loc[k, show]], past_jobs_same_item=len(hist["code"].get(k, [])),
                        past_jobs_same_family=len(hist["fam"].get(k[:4], [])), history=[r2(x, 3) for x in grid[k]]) for k in keep]))
    dump("auctions.json", dict(retrieved="2026-12-28", source="Texas Department of Transportation bid tabulations and contractor's estimate packages", auctions=out))


def sealed():
    D = pd.concat([pd.read_csv(RES / f"corrected_{cx.NAMES[s]}.csv", dtype={"cn": str, "job": str}, parse_dates=["date"]) for s in ("t1", "t2")], ignore_index=True)
    return D.assign(group=D.p_flip.map(group_of), cl=D.set + D.cluster.astype(str))


def rates(D, by):
    out = []
    for k, g in D.groupby(by, observed=True, sort=False):
        b = ev.cluster_boot(g.cl, lambda j: g.flip.values[j].mean(), n=2000)
        out.append(dict(group=str(k), contracts=len(g), flips=int(g.flip.sum()), said=r2(g.p_flip.mean(), 4), happened=r2(g.flip.mean(), 4), happened_range=[r2(x, 4) for x in ev.ci(b)]))
    return out


def rnd(o):
    if isinstance(o, dict): return {k: rnd(v) for k, v in o.items()}
    if isinstance(o, list): return [rnd(v) for v in o]
    return round(o, 4) if isinstance(o, float) and abs(o) < 100 else round(o) if isinstance(o, float) else o


def tests():
    D = sealed(); J = lambda n: json.loads((RES / f"{n}.json").read_text())
    df = J("definitions"); out = dict(headline=dict(contracts=df["pooled_sealed"]["n"], flips=df["pooled_sealed"]["flips"], rate=df["pooled_sealed"]["rate"], rate_range=df["pooled_sealed"]["rate_ci"],
        text="In about one in eight finished Texas highway contracts, the winning bid would not have ranked lowest if every bidder's submitted prices were applied to the quantities later paid.",
        condition="Prices are held fixed. Under other reasonable ways of counting, the 2021-2022 rate runs from 7.4% to 13.4%."))
    pick = lambda j: dict(contracts=j["n"], flips=j["flips"], rate=j["flip_rate"], rate_range=j["flip_rate_ci"], auc=dict(rerun=j["auc"]["p_flip"], gap=j["auc"]["simple_gap"], gap_and_disparity=j["auc"]["simple_gap_disparity"], all_simple=j["auc"]["simple_all_simple"]),
        auc_range=dict(rerun=j["auc_ci"]["p_flip"], gap=j["auc_ci"]["simple_gap"]), lead_over_gap=j["lead_over_gap"], lead_over_gap_range=j["lead_over_gap_ci"], lead_over_best_simple=j["lead_over_best_simple"],
        lead_over_best_simple_range=j["lead_over_best_simple_ci"], calibration_error=j["ece"], average_said=j["mean_forecast"], marks=j["marks"], bins=j["bins"], left_out={k: v for k, v in j["exclusions"].items() if k != "ok" and v})
    out["tests"] = []
    for s, lock, by in (("t1", "locked_2021_2022", "the locked script, once"), ("t2", "independent_check_2023_2024", "a separate audit in this project, with the frozen code, once")):
        cj = J(f"corrected_{cx.NAMES[s]}"); F = pd.read_csv(cx.FORECASTS[s], dtype={"cn": str, "job": str}, parse_dates=["date"]); c = pd.read_parquet(DATA / f"fixed_{s}_c.parquet").set_index("cn")
        done = F.cn.map(c.etype.isin(["FINL", "SUPP"]) & (c.cn_pkg == c.index)); half = F.date.dt.year.astype(str) + " " + np.where(F.date.dt.month > 6, "Jul-Dec", "Jan-Jun")
        out["tests"].append(dict(lettings=cx.NAMES[s].replace("_", "-"), run_by=by, forecasts=len(F), finished=int(done.sum()), finished_share=float(done.mean()),
            finished_share_by_half_year={k: float(v) for k, v in done.groupby(half).mean().items()}, as_run=pick(J(lock)), corrected=pick(cj) | dict(one_formula=cj["one_formula"])))
    out["pooled"] = df["pooled_sealed"] | dict(bins=rates(D.sort_values("p_flip"), pd.cut(D.sort_values("p_flip").p_flip, ev.BINS)), groups=rates(D.sort_values("p_flip"), "group"))
    out["definitions"] = [dict(rule=k, sets={cx.NAMES[s].replace("_", "-"): {q: x for q, x in v[s].items() if not (k.startswith("Count every") and "excess" in q)} for s in v}) for k, v in df["definitions"].items()]
    dump("results.json", rnd(out)); return out["pooled"]["groups"]


def money():
    E = [-1, 1e3, 3e3, 1e4, 3e4, 1e5, 3e5, 1e6, 1e7]; EP = [-1, .001, .003, .01, .03, .1, .3, 10]; out = dict(dollar_edges=[0] + E[1:], percent_edges=[0] + [100 * x for x in EP[1:]], sets=[])
    for s in ("t1", "t2"):
        it, c, M, paid = cx.load(s); Df = cx.definitions(it, paid)
        for rule in (RULE, RULE2):
            Y = cx.outcome_table(it, c, M, Df[rule]); f = Y[Y.flip == 1].merge(c[["cn", "county", "type", "date"]], on="cn").sort_values("excess", ascending=False)
            out["sets"].append(dict(lettings=cx.NAMES[s].replace("_", "-"), rule=rule, contracts=len(Y), flips=len(f), total=r2(f.excess.sum(), 0), share_of_dollars_paid=r2(f.excess.sum() / Y.low_final.sum(), 5),
                median=r2(f.excess.median(), 0), median_percent=r2(100 * f.excess_pct.median()), quarter_points=[r2(x, 0) for x in f.excess.quantile([.25, .75, .9])], largest=r2(f.excess.max(), 0),
                under_10k=int((f.excess < 1e4).sum()), over_100k=int((f.excess > 1e5).sum()), over_1m=int((f.excess > 1e6).sum()), over_1_percent_of_job=int((f.excess_pct > .01).sum()),
                dollars=np.histogram(f.excess, E)[0].tolist(), percent=np.histogram(f.excess_pct, EP)[0].tolist(),
                flips_list=[[x.cn, r2(x.excess, 0), r2(100 * x.excess_pct)] for x in f.itertuples()]))
    out["note"] = ("Contract 10223004 (seal coat, Walker County) shows $2.56M only because 9,806 tons of asphalt bought at a new price of $551.25, not the bid price of $525.00, count as none used. "
                   "Counting them removes that flip and brings the 2021-2022 total from $17.5M to $13.6M. Use the second rule for dollars.")
    dump("money.json", out)


def live(H, groups):
    L = pd.read_parquet(DATA / "live.parquet"); B = L[(L.bid_rank_sequence_number != "EE") & L.alternative_bid_code.isna()].copy()
    x = B.bid_code.str.extract(r"^(\d{3,4})-(\d{4})"); B["code"] = (x[0] + x[1]).str.zfill(8); B = B[B.code.notna()]
    h, fams, out, skipped = rerun.build_history(H), set(H.code.str[:4]), [], []
    for j, g in B.groupby("job"):
        g = g.drop_duplicates(["vendor_name", "bid_item_sequence_number", "code"]); g["row"] = g.code + "#" + g.bid_item_sequence_number.astype(str)
        M = g.pivot_table(index="row", columns="vendor_name", values="bid_item_unit_price_amount"); i = g.drop_duplicates("row").set_index("row").reindex(M.index); a = g.iloc[0]
        if M.shape[1] < 2 or M.isna().any().any():
            skipped.append(dict(project=j, why="one bidder" if M.shape[1] < 2 else "incomplete prices")); continue
        X = pd.DataFrame(dict(code=i.code, unit=i.measurement_unit, qty=i.bid_item_quantity, eng=i.engineer_s_estimate_unit)); t = g.groupby("vendor_name").bid_total_amount.first()
        s = rerun.score(X, M.values, h, j); v = X.qty * X.eng
        out.append(dict(project=j, let=a.project_actual_let_date[:10], county=a.county.title(), work=a.short_description, bidders=s["nb"], items=s["nit"], low_bid=r2(t.min()), gap_percent=r2(100 * (t.sort_values().iloc[1] / t.min() - 1)),
            group=group_of(s["p_flip"]), history_share=r2(v[X.code.str[:4].isin(fams)].sum() / v.sum(), 3), prices_rebuild_totals=bool((M.mul(X.qty, axis=0).sum() / t - 1).abs().max() < .001)))
    out.sort(key=lambda d: (["high", "medium", "low"].index(d["group"]), d["gap_percent"]))
    dump("december_2026.json", dict(retrieved="2026-12-28", history_through="lettings to the end of 2020", groups=[dict(name=n, flip_chance_from=a, flip_chance_to=b, **{k: v for k, v in next(g for g in groups if g["group"] == n).items() if k != "group"}) for n, a, b in GROUPS],
        contracts=out, not_scored=skipped))
    print(pd.Series([d["group"] for d in out]).value_counts().to_dict(), "history share under .8:", sum(d["history_share"] < .8 for d in out), "totals not rebuilt:", sum(not d["prices_rebuild_totals"] for d in out))


if __name__ == "__main__":
    pl.low_priority(); H = history(); auctions(H); g = tests(); money(); live(H, g)
