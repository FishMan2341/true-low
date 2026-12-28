"""Raw files -> tables -> forecasts and outcomes. Dates decide everything: a forecast for a letting may only use
packages whose printed REPORT DATE is at least KNOWN_LAG days before that letting."""
import os
import pathlib
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from . import bidtabs, evaluate, packages, rerun

KNOWN_LAG = pd.Timedelta(days=30)
MIN_COVER = .95
MIN_BUILT = .5
OPEN_END = pd.Timestamp("2020-12-31")


def low_priority():
    if os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)


def build_bids(zip_dir):
    """State-let construction contracts (sc*.zip). Returns contracts, items (one row per contract item), prices (long)."""
    C, I, P, seen = [], [], [], set()
    for z in sorted(pathlib.Path(zip_dir).glob("sc20*.zip")):
        with zipfile.ZipFile(z) as zf:
            for n in zf.namelist():
                got = bidtabs.parse_bidtab(zf.read(n).decode("latin1")) if n.upper().endswith(".TXT") else None
                if not got or (got[0]["cn"], got[0]["job"]) in seen:
                    continue
                h, bidders, items = got
                seen.add((h["cn"], h["job"]))
                low = min(bidders, key=lambda b: b[1]) if bidders else (None, None, "")
                C.append({**h, "nb": len(bidders), "low_name": low[2], "low_total": low[1]})
                codes = pd.Series([i[0] for i in items]).value_counts()
                for c, d, u, q, e, pr in items:
                    if codes[c] == 1 and q > 0:  # a code listed twice cannot be matched to one paid quantity
                        I.append((h["cn"], c, d, u, q, e))
                        P += [(h["cn"], c, b, v) for b, v in pr.items()]
    C = pd.DataFrame(C)
    C["date"] = pd.to_datetime(C.date, format="%m/%d/%y")
    C["firm"] = C.low_name.str.upper().str.replace(r"[^A-Z0-9]", "", regex=True)
    return C, pd.DataFrame(I, columns="cn code desc unit qty eng".split()), pd.DataFrame(P, columns="cn code bidder price".split())


def _one(p):
    try:
        h, it = packages.parse_pdf(p)
    except Exception as e:  # unreadable file: recorded, never silently dropped
        return dict(job=p.stem, err=repr(e)), []
    return dict(job=p.stem, **h), [(p.stem, i[1], i[4], i[5], i[6], i[7], i[8]) for i in it]


def build_packages(paths, workers=4):
    H, I = [], []
    with ProcessPoolExecutor(workers, initializer=low_priority) as ex:
        for h, i in ex.map(_one, paths, chunksize=16):
            H.append(h); I += i
    H = pd.DataFrame(H)
    for c in ("cn", "etype", "report", "err"):
        if c not in H:
            H[c] = None
    H["report"] = pd.to_datetime(H.report, format="%m/%d/%y", errors="coerce")
    return H, pd.DataFrame(I, columns="job code p bq co pq amt".split())  # one row per printed line


def at_bid_price(paid, low, all_lines=False):
    """Keep only package lines paid at the low bidder's own unit price, then add them up per item.

    Work added later under the same item code at a newly negotiated price is new work, like an added item.
    low: cn, job, code, low_price."""
    x = paid.merge(low, on=["job", "code"])
    if not all_lines:
        x = x[(x.p - x.low_price).abs() <= np.maximum(.006, .01 * x.low_price)]
    return x.groupby(["cn", "code"])[["bq", "co", "pq", "amt"]].sum().reset_index()


def price_matrix(prices):
    return {cn: g.pivot_table(index="code", columns="bidder", values="price") for cn, g in prices.groupby("cn")}


def finished(contracts, items, matrices, heads, paid, all_lines=False, min_built=MIN_BUILT):
    """Join bids to packages. Returns (items with r, contract table with status). status explains every exclusion."""
    c = contracts.merge(heads, on="job", how="left", suffixes=("", "_pkg"))
    c["status"] = np.select([c.nb < 2, c.cn_pkg.isna(), c.cn_pkg != c.cn, ~c.etype.isin(["FINL", "SUPP"])],
                            ["one bidder", "no package", "package is for another letting", "not final"], "ok")
    it = items[items.cn.isin(c.cn)].merge(c[["cn", "job"]], on="cn")
    G = {cn: g.set_index("code").qty for cn, g in it.groupby("cn") if cn in matrices}
    low = pd.concat([matrices[cn][matrices[cn].mul(q, axis=0).sum().idxmin()].rename("low_price").rename_axis("code").reset_index().assign(cn=cn)
                     for cn, q in G.items()])
    it = it.merge(low, on=["cn", "code"], how="left")
    it = it.merge(at_bid_price(paid, it[["cn", "job", "code", "low_price"]], all_lines), on=["cn", "code"], how="left")
    ok = it.bq.notna() & np.isclose(it.bq, it.qty, rtol=.002)
    it["r"] = np.where(ok, it.pq / it.qty, np.nan)
    it["r_no_co"] = np.where(ok, ((it.pq - it.co) / it.qty).clip(lower=0), np.nan)
    allv = {cn: m.mul(items_q, axis=0).sum(1) for cn, m, items_q in
            ((cn, matrices[cn], q) for cn, q in G.items())}
    v = pd.concat(allv, names=["cn", "code"]).rename("allbids").reset_index() if allv else pd.DataFrame(columns=["cn", "code", "allbids"])
    it = it.merge(v, on=["cn", "code"], how="left")
    cover = it.allbids.where(it.r.notna(), 0).groupby(it.cn).sum() / it.allbids.groupby(it.cn).sum()
    c["cover"] = c.cn.map(cover)
    c.loc[(c.status == "ok") & ~(c.cover > MIN_COVER), "status"] = "under 95% of bid value matched"
    low_bid = (it.qty * it.low_price).groupby(it.cn).sum()
    c["built"] = c.cn.map((it.r.fillna(1) * it.qty * it.low_price).groupby(it.cn).sum() / low_bid)
    # items deleted by change order, often swapped for a similar item at a new price
    gone = it.co <= -.9 * it.qty
    c["deleted_share"] = c.cn.map((it.qty * it.low_price).where(gone, 0).groupby(it.cn).sum() / low_bid)
    c.loc[(c.status == "ok") & ~(c.built >= min_built), "status"] = "under half the bid paid at bid prices"
    c["known"] = c.report + KNOWN_LAG
    it["val"] = it.qty * it.eng
    return it, c


def history_items(it, c, let_through=None):
    ok = c[(c.status == "ok") & c.known.notna()]
    if let_through is not None:
        ok = ok[ok.date <= let_through]
    return it.merge(ok[["cn", "known", "date"]], on="cn")


def forecast(cns, contracts, items, matrices, hist_items, draws=rerun.DRAWS):
    """One forecast per contract using only history known by its letting date."""
    G = {k: g for k, g in items[items.cn.isin(cns)].groupby("cn")}
    out = []
    for dt, g in contracts[contracts.cn.isin(cns)].groupby("date"):
        H = hist_items[hist_items.known <= dt]
        if not len(H):
            continue
        hist = rerun.build_history(H)
        for cn in g.cn:
            m = matrices[cn].reindex(G[cn].code).values
            out.append({**rerun.score(G[cn], m, hist, cn, draws), "history_contracts": H.cn.nunique()})
    F = pd.DataFrame(out)
    return F.merge(contracts[["cn", "job", "date", "firm"]], on="cn")


def outcomes(cns, it, matrices, col="r"):
    out = []
    for cn, g in it[it.cn.isin(cns)].groupby("cn"):
        o = rerun.outcome(g, matrices[cn].reindex(g.code).values, g[col].values)
        if o:
            out.append({"cn": cn, **o})
    return pd.DataFrame(out)
