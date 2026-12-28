"""Corrections and extra checks made AFTER the sealed tests (28 Dec 2026). See AMENDMENTS.md.

Nothing here changes a forecast: the committed files in forecasts/ are read as they are.
  python -m truelow.corrected read <set> <folder of packages>   parse packages with the corrected reader
  python -m truelow.corrected tables                            write results/corrected_*.json
Sets: open (lettings to 2020), t1 (2021-2022), t2 (2023-2024)."""
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import evaluate as ev, packages_fixed, pipeline as pl, rerun
from .locked_test import judge

DATA, RES = pathlib.Path("data"), pathlib.Path("results")
FORECASTS = dict(t1="forecasts/sealed_2021_2022.csv", t2="forecasts/sealed_2023_2024.csv")
NAMES = dict(open="open_to_2020", t1="2021_2022", t2="2023_2024")
SMALL_ITEMS = ("0168", "0506", "6185")  # watering, erosion control, crash trucks


def _one(p):
    try:
        h, it = packages_fixed.parse_pdf(p)
    except Exception as e:
        return dict(job=p.stem, err=repr(e)), []
    return dict(job=p.stem, **h), [(p.stem, *i) for i in it]


def read(name, folder):
    H, I = [], []
    with ProcessPoolExecutor(4, initializer=pl.low_priority) as ex:
        for h, i in ex.map(_one, sorted(pathlib.Path(folder).glob("*.pdf")), chunksize=16):
            H.append(h); I += i
    H = pd.DataFrame(H)
    H["report"] = pd.to_datetime(H.report, format="%m/%d/%y", errors="coerce")
    I = pd.DataFrame(I, columns="job line code desc unit p bq co pq amt".split())
    H.to_parquet(DATA / f"fixed_{name}_heads.parquet"); I.to_parquet(DATA / f"fixed_{name}_paid.parquet")
    q = (I.groupby("job").amt.sum() / H.set_index("job").earned).replace(np.inf, np.nan).dropna()
    print(name, "packages", len(H), "unreadable", int(H.err.notna().sum()) if "err" in H else 0, "lines", len(I),
          f"| line amounts add up to the printed item earnings within .1%: {((q - 1).abs() < .001).mean():.4f} of {len(q)}")


def load(name):
    """Returns (items with r, contracts with status, price matrices, package lines)."""
    C, I, P = (pd.read_parquet(DATA / f"{n}.parquet") for n in ("contracts", "items", "prices"))
    H, paid = (pd.read_parquet(DATA / f"fixed_{name}_{k}.parquet") for k in ("heads", "paid"))
    if name in FORECASTS:
        C = C[C.cn.isin(pd.read_csv(FORECASTS[name], dtype=str).cn)]
    else:
        C = C[C.job.isin(H.job) & (C.date <= pl.OPEN_END)]
    M = pl.price_matrix(P[P.cn.isin(C.cn)])
    it, c = pl.finished(C, I, M, H, paid)
    return it, c, M, paid


def other_price_lines(it, paid):
    """Quantities paid under the same item code but at a price other than the bid price, on lines added after the bid."""
    x = paid[(paid.bq == 0) & (paid.pq != 0)].merge(it.loc[it.r.notna(), ["cn", "job", "code", "low_price", "co"]], on=["job", "code"], suffixes=("", "_item"))
    x = x[(x.p - x.low_price).abs() > np.maximum(.006, .01 * x.low_price)]
    near = (x.low_price > 0) & ((x.p / x.low_price - 1).abs() <= .25)
    f = lambda z: z.groupby(["cn", "code"]).pq.sum()
    return f(x), f(x[near | (x.co_item < 0)])


def definitions(it, paid):
    """Final / bid quantity ratio per item under each way of counting. None = unchanged."""
    k = pd.MultiIndex.from_frame(it[["cn", "code"]])
    every, same = (pd.Series(s.reindex(k).fillna(0).values, it.index) / it.qty for s in other_price_lines(it, paid))
    r = it.r
    gone = (it.co <= -.9 * it.qty) & r.notna()
    return {
        "Quantity paid at the bid price (the rule used in the tests)": r,
        "Also count the same item bought at a renegotiated price": r + same,
        "Count every line under the item code, at any price": r + every,
        "Items deleted by change order stay at the planned quantity": r.mask(gone, 1.),
        "Remove all change-order quantities": it.r_no_co,
        "Lump-sum items stay at the planned quantity": r.mask(it.unit == "LS", 1.),
        "Items never paid at the bid price stay at the planned quantity": r.mask(r == 0, 1.),
        "No item may halve or double": r.clip(.5, 2),
        "Leave out watering, erosion control and crash trucks": r.mask(it.code.str[:4].isin(SMALL_ITEMS), 1.),
    }


def outcome_table(it, c, M, r):
    """Outcomes under one definition, with the same inclusion rules as the locked test (at least half the low bid built)."""
    x = it.assign(rr=r)
    w = x.qty * x.low_price
    built = (x.rr.fillna(1) * w).groupby(x.cn).sum() / w.groupby(x.cn).sum()
    ok = c.cn[c.status.isin(["ok", "under half the bid paid at bid prices"]) & (c.cn.map(built) >= pl.MIN_BUILT)]
    return pl.outcomes(ok, x, M, "rr")


def noise_ratio(cns, C, I, M, hist):
    """The one-formula rival: expected lead of each rival divided by the usual quantity noise of the items on which prices differ.
    Uses the same item histories as the model; the smallest value over all rivals. No simulation, nothing fitted."""
    out = {}
    G = {k: g for k, g in I[I.cn.isin(cns)].groupby("cn")}
    for dt, g in C[C.cn.isin(cns)].groupby("date"):
        h = hist[(hist.known <= dt) & hist.r.notna()]
        h = h.assign(r=h.r.clip(0, rerun.CAP), sz=rerun.size_class(h.val), ls=h.unit == "LS")
        S = h.groupby(["ls", "sz"]).r.agg(["mean", "std"]); K = h.groupby("code").r.agg(["mean", "std", "count"])
        for cn in g.cn:
            i = G[cn]; V = M[cn].reindex(i.code).values * i.qty.values[:, None]
            V = V[:, np.argsort(V.sum(0), kind="stable")]
            s = S.reindex(pd.MultiIndex.from_arrays([i.unit == "LS", rerun.size_class(i.qty * i.eng)]))
            k = K.reindex(i.code); n = k["count"].fillna(0).values; w = n / (n + rerun.K)
            sd = np.sqrt(w * k["std"].fillna(0).values ** 2 + (1 - w) * s["std"].fillna(h.r.std()).values ** 2)
            mu = w * k["mean"].fillna(1).values + (1 - w) * s["mean"].fillna(1).values
            d = V[:, 1:] - V[:, :1]
            out[cn] = float((d * mu[:, None]).sum(0).__truediv__(np.sqrt((d ** 2 * sd[:, None] ** 2).sum(0)) + 1e-9).min())
    return pd.Series(out)


def tables():
    pl.low_priority()
    C, I, P = (pd.read_parquet(DATA / f"{n}.parquet") for n in ("contracts", "items", "prices"))
    hist = pl.history_items(*(pd.read_parquet(DATA / f"open_{k}.parquet") for k in ("it", "c")), let_through=pl.OPEN_END)  # the model's own histories
    defs, both = {}, []
    for name in NAMES:
        it, c, M, paid = load(name)
        F = pd.read_csv(FORECASTS[name], dtype={"cn": str, "job": str}, parse_dates=["date"]) if name in FORECASTS else None
        for label, r in definitions(it, paid).items():
            Y = outcome_table(it, c, M, r); y = Y.flip
            row = dict(n=len(Y), flips=int(y.sum()), rate=float(y.mean()), median_excess=float(Y.excess[y == 1].median()),
                       total_excess=float(Y.excess.sum()), largest_excess=float(Y.excess.max()), flips_over_1pct_of_job=float((Y.excess_pct > .01).mean()))
            if F is not None:
                D = F.merge(Y, on="cn"); v = D.flip.values; p, g, s = D.p_flip.values, D.simple_gap.values, D.simple_all_simple.values; s2 = D.simple_gap_disparity.values
                B = ev.cluster_boot(D.cluster, lambda k: [ev.auc(v[k], p[k]), ev.auc(v[k], g[k]), ev.auc(v[k], s[k]), ev.auc(v[k], s2[k]), v[k].mean()], n=2000)
                a = [float(ev.auc(v, z)) for z in (p, g, s, s2)]; b = 2 if a[2] >= a[3] else 3
                row |= dict(auc=a[0], auc_gap=a[1], auc_best_simple=a[b], lead_over_gap_ci=ev.ci(B[:, 0] - B[:, 1]), lead_over_best_simple_ci=ev.ci(B[:, 0] - B[:, b]), rate_ci=ev.ci(B[:, 4]))
            defs.setdefault(label, {})[name] = row
        first = outcome_table(it, c, M, it.r)
        it.to_parquet(DATA / f"fixed_{name}_it.parquet"); c.to_parquet(DATA / f"fixed_{name}_c.parquet"); first.to_parquet(DATA / f"fixed_{name}_out.parquet")
        if F is None:
            print("open", len(first), int(first.flip.sum())); continue
        D = F.merge(first, on="cn"); R = judge(D)
        R = dict(what="Committed forecasts scored again with the corrected package reader. A correction after the test, not a new test.", **R)
        R["exclusions"] = {k: int(v) for k, v in c.status.value_counts().items()}
        D["one_formula"] = -D.cn.map(noise_ratio(D.cn, C, I, M, hist))
        D["set"] = name
        D.to_csv(RES / f"corrected_{NAMES[name]}.csv", index=False)
        v, p, o = D.flip.values, D.p_flip.values, D.one_formula.values
        B = ev.cluster_boot(D.cluster, lambda k: [ev.auc(v[k], p[k]), ev.auc(v[k], o[k])])
        R["one_formula"] = dict(auc=float(ev.auc(v, o)), auc_ci=ev.ci(B[:, 1]), lead_of_rerun=float(ev.auc(v, p) - ev.auc(v, o)), lead_of_rerun_ci=ev.ci(B[:, 0] - B[:, 1]))
        (RES / f"corrected_{NAMES[name]}.json").write_text(json.dumps(R, indent=1))
        both.append(D); print(name, R["n"], R["flips"], R["auc"], R["one_formula"], R["marks"])
    D = pd.concat(both, ignore_index=True)
    D["cl"] = D.set + D.cluster.astype(str)
    v, X = D.flip.values, [D[n].values for n in ("p_flip", "simple_gap", "simple_gap_disparity", "simple_all_simple", "one_formula")]
    B = ev.cluster_boot(D.cl, lambda k: [ev.auc(v[k], x[k]) for x in X] + [v[k].mean()])
    nm = ("rerun", "gap", "gap_and_disparity", "all_simple", "one_formula")
    pooled = dict(n=len(D), flips=int(v.sum()), rate=float(v.mean()), rate_ci=ev.ci(B[:, 5]), auc={n: float(ev.auc(v, x)) for n, x in zip(nm, X)},
                  lead_of_rerun_ci={n: ev.ci(B[:, 0] - B[:, i]) for i, n in enumerate(nm) if i})
    (RES / "definitions.json").write_text(json.dumps(dict(definitions=defs, pooled_sealed=pooled), indent=1))
    print(json.dumps(pooled, indent=1))
    for k, d in defs.items():
        print(f"{k[:60]:60s}", *(f"{x['flips']}/{x['n']} {100 * x['rate']:.1f}% {x.get('auc', 0):.3f} {x.get('auc_gap', 0):.3f} ${x['total_excess'] / 1e6:.1f}M |" for x in d.values()))


if __name__ == "__main__":
    pl.low_priority()
    tables() if sys.argv[1] == "tables" else read(sys.argv[2], sys.argv[3])
