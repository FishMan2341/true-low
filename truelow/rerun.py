"""The score. Re-run one auction at plausible final quantities and count how often the low bidder loses.

FROZEN settings: RHO, K, DRAWS. No fitted coefficients.
"""
import zlib

import numpy as np
import pandas as pd
from scipy.special import ndtr

RHO, K, DRAWS = 0.5, 40, 4000
EDGES = [-1, 2000, 10000, 50000, 250000, 1e12]  # engineer's-estimate dollars per item
CAP = 5.0  # final/bid ratio is capped at 5 inside the history


def size_class(dollars):
    return pd.cut(dollars, EDGES, labels=False)


def build_history(items):
    """items: finished contracts, one row per item with code, unit, val (engineer's dollars), r (final/bid quantity)."""
    h = items[items.r.notna()].assign(r=lambda d: d.r.clip(0, CAP), sz=lambda d: size_class(d.val), ls=lambda d: d.unit == "LS")
    return dict(code={k: g.values for k, g in h.groupby("code").r},
                fam={k: g.values for k, g in h.groupby(h.code.str[:4]).r},
                sz={k: (g.values if len(g) < 3000 else g.sample(3000, random_state=0).values)
                    for k, g in h.groupby(["ls", "sz"]).r})


def mixture(code, unit, sz, hist, k=K):
    """Pooled ratios and weights: item code first, then item family, then dollar-size class."""
    a, b = hist["code"].get(code, np.empty(0)), hist["fam"].get(code[:4], np.empty(0))
    g = hist["sz"].get((unit == "LS", sz), np.ones(1))
    wa = len(a) / (len(a) + k)
    wb = (1 - wa) * len(b) / (len(b) + k)
    x = np.concatenate([a, b, g])
    w = np.concatenate([np.full(len(a), wa / max(len(a), 1)), np.full(len(b), wb / max(len(b), 1)),
                        np.full(len(g), (1 - wa - wb) / len(g))])
    o = np.argsort(x, kind="stable")
    return x[o], w[o]


def draw_ratios(codes, units, szs, hist, seed, draws=DRAWS, rho=RHO, k=K):
    rng = np.random.default_rng(seed)
    z = {f: rng.standard_normal(draws) for f in sorted({c[:4] for c in codes})}
    out = np.empty((len(codes), draws))
    for i, (c, u, s) in enumerate(zip(codes, units, szs)):
        x, w = mixture(c, u, s, hist, k)
        cw = np.cumsum(w)
        q = ndtr(np.sqrt(rho) * z[c[:4]] + np.sqrt(1 - rho) * rng.standard_normal(draws)) * cw[-1]
        out[i] = x[np.minimum(np.searchsorted(cw, q), len(x) - 1)]
    return out


def seed_for(cn):
    return zlib.crc32(str(cn).encode())


def score(items, prices, hist, cn, draws=DRAWS):
    """items: code, unit, qty, eng (rows aligned with prices). prices: items x bidders array of unit prices.

    Returns bid-day features and p_flip, the share of re-runs in which some rival beats the low bidder."""
    V = prices * items.qty.values[:, None]
    tot = V.sum(0)
    o = np.argsort(tot, kind="stable")
    V, tot = V[:, o], tot[o]
    R = draw_ratios(items.code.values, items.unit.values, size_class(items.qty * items.eng), hist, seed_for(cn), draws)
    T = R.T @ V
    d = V[:, 1] - V[:, 0]
    return dict(cn=cn, p_flip=float((T[:, 1:].min(1) < T[:, 0]).mean()), gap=tot[1] / tot[0] - 1, nb=len(tot), low=tot[0],
                disp=np.abs(d).sum() / tot[0], hhi=np.sqrt((d ** 2).sum()) / tot[0], close=int((tot / tot[0] - 1 < .05).sum() - 1), nit=len(items))


def outcome(items, prices, ratio):
    """Re-price every bid at paid quantities. ratio = paid / bid quantity (missing treated as unchanged)."""
    V = prices * items.qty.values[:, None]
    tot = V.sum(0)
    o = np.argsort(tot, kind="stable")
    f = (V * np.nan_to_num(np.asarray(ratio, float), nan=1.0)[:, None]).sum(0)
    w = o[0]
    if f[w] <= 0:
        return None  # nothing built
    b = int(f.argmin())
    return dict(flip=int(f[b] < f[w]), runnerup_cheaper=int(f[o[1]] < f[w]), low_final=f[w], best_final=f[b], excess=f[w] - f[b], excess_pct=f[w] / f[b] - 1 if f[b] > 0 else np.nan)
