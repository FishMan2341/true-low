"""The locked test, exactly as PREREG.md. Needs no network. Runs once: refuses if it was ever started.
Usage: python -m truelow.locked_test <forecast csv> <folder of packages> <result name> [--rehearsal]"""
import json, pathlib, sys
import numpy as np, pandas as pd
from . import evaluate as ev, pipeline as pl

DATA = pathlib.Path("data")
SIMPLE = ["simple_gap", "simple_gap_disparity", "simple_all_simple"]


def judge(D):
    y = D.flip.values; names = ["p_flip"] + SIMPLE; X = [D[n].values for n in names]
    A = dict(zip(names, (float(ev.auc(y, x)) for x in X)))
    B = ev.cluster_boot(D.cluster, lambda k: [ev.auc(y[k], x[k]) for x in X] + [y[k].mean(), D.p_flip.values[k].mean() - y[k].mean()])
    best = max(SIMPLE, key=A.get); j = names.index(best)
    R = dict(n=len(D), flips=int(y.sum()), clusters=int(D.cluster.nunique()), auc=A, auc_ci={n: ev.ci(B[:, i]) for i, n in enumerate(names)},
             lead_over_gap=A["p_flip"] - A["simple_gap"], lead_over_gap_ci=ev.ci(B[:, 0] - B[:, 1]),
             best_simple=best, lead_over_best_simple=A["p_flip"] - A[best], lead_over_best_simple_ci=ev.ci(B[:, 0] - B[:, j]),
             ece=float(ev.ece(y, D.p_flip)), mean_forecast=float(D.p_flip.mean()), flip_rate=float(y.mean()), flip_rate_ci=ev.ci(B[:, len(names)]),
             mean_miss_ci=ev.ci(B[:, len(names) + 1]))
    b = pd.cut(D.p_flip, ev.BINS); R["bins"] = [dict(bin=str(k), n=len(g), said=float(g.p_flip.mean()), got=float(g.flip.mean())) for k, g in D.groupby(b, observed=True)]
    R["marks"] = dict(primary=bool(R["lead_over_gap_ci"][0] > 0), s1_best_simple=bool(R["lead_over_best_simple_ci"][0] > 0),
                      s2_calibration=bool(R["ece"] <= .04 and abs(R["mean_forecast"] - R["flip_rate"]) <= .03),
                      s3_one_in_nine=bool(R["flip_rate_ci"][0] <= .111 <= R["flip_rate_ci"][1]), enough_data=bool(len(D) >= 800 and y.sum() >= 60))
    return R


def main(fc, folder, name, rehearsal=False):
    pl.low_priority(); out = pathlib.Path("results") / f"{name}.json"
    mark = out.with_suffix(".started")
    if not rehearsal:  # one run only; an interrupted run leaves this marker behind
        assert not out.exists() and not mark.exists(), "already run once"
        mark.write_text(pd.Timestamp.now().isoformat())
    F = pd.read_csv(fc, dtype={"cn": str, "job": str}, parse_dates=["date"])
    C, I, P = (pd.read_parquet(DATA / f"{n}.parquet") for n in ("contracts", "items", "prices"))
    C = C[C.cn.isin(F.cn)]; M = pl.price_matrix(P[P.cn.isin(F.cn)])
    paths = [p for p in (pathlib.Path(folder) / f"{j}.pdf" for j in sorted(set(F.job))) if p.exists()]
    H, paid = pl.build_packages(paths); it, c = pl.finished(C, I, M, H, paid)
    ok = c.cn[c.status == "ok"]; Y = pl.outcomes(ok, it, M); st = c.status.value_counts().to_dict(); st["nothing built"] = len(ok) - len(Y)
    D = F.merge(Y, on="cn")
    if not rehearsal:
        D.to_csv(out.with_suffix(".csv"), index=False)
    R = judge(D); R["exclusions"] = {k: int(v) for k, v in st.items()}
    R["by_year"] = {int(y): dict(n=len(g), flips=int(g.flip.sum()), auc_rerun=float(ev.auc(g.flip, g.p_flip)), auc_gap=float(ev.auc(g.flip, -g.gap))) for y, g in D.groupby(D.date.dt.year)}
    y2 = pl.outcomes(D.cn, it, M, "r_no_co").set_index("cn").flip.reindex(D.cn); k = y2.notna().values
    R["without_change_orders"] = dict(n=int(k.sum()), rate=float(y2.mean()), auc_rerun=float(ev.auc(y2.values[k], D.p_flip.values[k])), auc_gap=float(ev.auc(y2.values[k], -D.gap.values[k])))
    R["sensitivity"] = {}
    for nm, kw, sub in (("including jobs under half built as bid", dict(min_built=0), None), ("first freeze rule: all lines under an item code", dict(all_lines=True, min_built=0), None),
                        ("change orders deleted under 5% of the bid", {}, .05)):
        i2, c2 = pl.finished(C, I, M, H, paid, **kw); k2 = c2.cn[(c2.status == "ok") & ((c2.deleted_share < sub) if sub else True)]
        D2 = F.merge(pl.outcomes(k2, i2, M), on="cn"); j = judge(D2)
        R["sensitivity"][nm] = {q: j[q] for q in ("n", "flips", "flip_rate", "lead_over_gap", "lead_over_gap_ci", "best_simple", "lead_over_best_simple", "lead_over_best_simple_ci")} | dict(auc=j["auc"]["p_flip"], auc_gap=j["auc"]["simple_gap"])
    R["excess_dollars"] = dict(total_low_final=float(D.low_final.sum()), total=float(D.excess.sum()), median=float(D.excess[D.flip == 1].median()), median_pct=float(D.excess_pct[D.flip == 1].median()))
    if not rehearsal:
        out.write_text(json.dumps(R, indent=1))
        it.to_parquet(DATA / f"{name}_it.parquet"); c.to_parquet(DATA / f"{name}_c.parquet"); H.to_parquet(DATA / f"{name}_heads.parquet")
    print(json.dumps(R, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4], rehearsal="--rehearsal" in sys.argv)
