"""AUC, clustered bootstrap, simple comparison models, calibration."""
import numpy as np
from scipy.stats import rankdata


def auc(y, p):
    y = np.asarray(y); n1 = y.sum(); n0 = len(y) - n1
    return (rankdata(p)[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def cluster_boot(clusters, stat, n=5000, seed=20261228):
    """Resample whole clusters; stat(index array) -> float or tuple."""
    rng = np.random.default_rng(seed)
    _, inv = np.unique(np.asarray(clusters), return_inverse=True)
    groups = [np.flatnonzero(inv == i) for i in range(inv.max() + 1)]
    return np.array([stat(np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])) for _ in range(n)])


def ci(x):
    return [float(v) for v in np.percentile(x, [2.5, 97.5])]


def simple_features(d):
    return dict(lg=np.log(d.gap.clip(1e-4)), ld=np.log(d.disp.clip(1e-4)), lh=np.log(d.hhi.clip(1e-4)), nb=np.log(d.nb),
                close=d.close, lw=np.log(d.low), ln=np.log(d.nit))


SIMPLE = {"gap": ["lg"], "gap+disparity": ["lg", "ld"], "all simple": ["lg", "ld", "lh", "nb", "close", "lw", "ln"]}


def fit_simple(d, y):
    """Logistic regressions on bid-day facts. Returns {name: dict(cols, mean, sd, coef, b0)} (plain numbers, so they can be frozen)."""
    from sklearn.linear_model import LogisticRegression
    X = simple_features(d); out = {}
    for name, cols in SIMPLE.items():
        A = np.column_stack([X[c] for c in cols]); mu, sd = A.mean(0), A.std(0)
        m = LogisticRegression(C=.3).fit((A - mu) / sd, y)
        out[name] = dict(cols=cols, mean=mu.tolist(), sd=sd.tolist(), coef=m.coef_[0].tolist(), b0=float(m.intercept_[0]))
    return out


def predict_simple(model, d):
    X = simple_features(d); A = np.column_stack([X[c] for c in model["cols"]])
    return 1 / (1 + np.exp(-(((A - model["mean"]) / np.array(model["sd"])) @ np.array(model["coef"]) + model["b0"])))


BINS = np.array([-1, .02, .05, .1, .2, .3, .4, 1])


def ece(y, p):
    """Expected calibration error over seven fixed bins."""
    b = np.digitize(p, BINS[1:-1], right=True); y, p = np.asarray(y), np.asarray(p)
    return sum(abs(p[b == i].mean() - y[b == i].mean()) * (b == i).mean() for i in np.unique(b))
