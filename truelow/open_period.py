"""Rebuild the open period (lettings through 2020) and re-check the score under the strict known-by-bid-day rule.
Usage: python -m truelow.open_period <raw folder with bidtab/ and cis/>"""
import json, pathlib, sys
import numpy as np, pandas as pd
from . import evaluate as ev, pipeline as pl

DATA = pathlib.Path("data")


def main(raw):
    pl.low_priority(); raw = pathlib.Path(raw)
    C, I, P = pl.build_bids(raw / "bidtab")
    C.to_parquet(DATA / "contracts.parquet"); I.to_parquet(DATA / "items.parquet"); P.to_parquet(DATA / "prices.parquet")
    O = C[C.date <= pl.OPEN_END]
    paths = [raw / "cis" / f"{j}.pdf" for j in sorted(set(O.job)) if (raw / "cis" / f"{j}.pdf").exists()]
    H, paid = pl.build_packages(paths); H.to_parquet(DATA / "open_heads.parquet"); paid.to_parquet(DATA / "open_paid.parquet")
    M = pl.price_matrix(P[P.cn.isin(O.cn)])
    it, c = pl.finished(O, I, M, H, paid); it.to_parquet(DATA / "open_it.parquet"); c.to_parquet(DATA / "open_c.parquet")
    print(c.status.value_counts().to_dict()); hist = pl.history_items(it, c)
    ok = c[(c.status == "ok")]
    F = pl.forecast(ok.cn[ok.date >= "2018-01-01"], O, I, M, hist); Y = pl.outcomes(ok.cn, it, M)
    print("flip rate, all open:", len(Y), Y.flip.sum(), Y.flip.mean().round(4))
    D = F.merge(Y, on="cn"); D.to_parquet(DATA / "open_scored.parquet")
    for y in (2018, 2019, 2020):
        a, b = D[D.date.dt.year < y], D[D.date.dt.year == y]
        S = {"rerun": b.p_flip.values}
        if len(a) > 50: S |= {k: ev.predict_simple(m, b) for k, m in ev.fit_simple(a, a.flip).items()}
        else: S["gap"] = -b.gap.values
        f = b.flip.values
        B = ev.cluster_boot(b.firm, lambda k: [ev.auc(f[k], s[k]) for s in S.values()], 1000)
        print(y, len(b), f.sum(), "history", int(b.history_contracts.min()), int(b.history_contracts.max()), {k: round(ev.auc(f, s), 3) for k, s in S.items()},
              "lead over", {k: [round(v, 3) for v in ev.ci(B[:, 0] - B[:, j])] for j, k in enumerate(S) if j}, "mean p", b.p_flip.mean().round(3), "rate", f.mean().round(3), "ece", round(ev.ece(f, b.p_flip), 3))


if __name__ == "__main__":
    main(sys.argv[1])
