"""Write every sealed-period forecast from bids and open-period history only. Opens no sealed outcome.
Usage: python -m truelow.freeze <sealed_ids.csv>"""
import json, pathlib, sys
import pandas as pd
from . import evaluate as ev, pipeline as pl

DATA, OUT = pathlib.Path("data"), pathlib.Path("forecasts")


def main(ids):
    pl.low_priority()
    C, I, P = (pd.read_parquet(DATA / f"{n}.parquet") for n in ("contracts", "items", "prices"))
    it, c, D = (pd.read_parquet(DATA / f"{n}.parquet") for n in ("open_it", "open_c", "open_scored"))
    assert c.date.max() <= pl.OPEN_END and D.date.max() <= pl.OPEN_END
    hist = pl.history_items(it, c, let_through=pl.OPEN_END)
    models = ev.fit_simple(D, D.flip); (OUT / "simple_models.json").write_text(json.dumps(models, indent=1))
    s = set(pd.read_csv(ids, dtype=str).cn); S = C[C.cn.isin(s) & (C.nb >= 2)]
    for a, b, name in (("2021-01-01", "2022-12-31", "sealed_2021_2022"), ("2023-01-01", "2024-12-31", "sealed_2023_2024")):
        t = S[(S.date >= a) & (S.date <= b)]
        F = pl.forecast(t.cn, C, I, pl.price_matrix(P[P.cn.isin(t.cn)]), hist)
        for k, m in models.items():
            F["simple_" + k.replace("+", "_").replace(" ", "_")] = ev.predict_simple(m, F)
        # firms are needed for clustering only: publish a neutral cluster number, not a name
        F["cluster"] = F.groupby("firm").ngroup(); F = F.drop(columns="firm").sort_values(["date", "cn"])
        F["date"] = F.date.dt.date; F.round(6).to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), len(F), F.date.min(), F.date.max(), "clusters", F.cluster.nunique(), "history", F.history_contracts.min(), F.history_contracts.max(), "mean p", F.p_flip.mean().round(4))


if __name__ == "__main__":
    main(sys.argv[1])
