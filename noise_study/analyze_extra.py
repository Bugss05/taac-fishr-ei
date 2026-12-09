"""Tables of the two extra experiments (theory/protocol_extra_experiments.md). Trains nothing.

    python -m noise_study.analyze_extra
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

from shared.stats import holm

ROOT = Path(__file__).resolve().parents[1]
NS, EX = ROOT / "results" / "noise_study", ROOT / "results" / "extra"
NOISES = [0.0, 0.05, 0.10, 0.25]
RIVALS = ["random", "erm", "erm_errors", "eiil"]


def pick(g):
    """Best mean validation score over the 10 seeds -> that configuration's rows, by seed."""
    g = g[g.val_metric.notna()]
    st = g.groupby(["rho", "setting"]).val_metric.agg(["mean", "count"])
    st = st[st["count"] == st["count"].max()]
    rho, setting = st["mean"].idxmax()
    return rho, setting, g[(g.rho == rho) & (g.setting == setting)].set_index("seed").sort_index()


def wil(a, b):
    i = a.index.intersection(b.index)
    d = (a[i] - b[i]).to_numpy()
    return float(wilcoxon(d, method="exact").pvalue) if np.any(d != 0) else 1.0


def repair():
    new = pd.read_csv(EX / "repair" / "grid.csv")
    rows, tests, per_seed = [], [], []
    for noise in NOISES:
        folder = NS / f"waterbirds_noise{noise:.2f}"
        old = pd.read_csv(folder / "grid_val.csv")
        infer = json.loads((folder / "selected_hparams.json").read_text())["None"]["eiil"]["infer"]
        old = old[(old.method != "eiil") | (old.infer == infer)].assign(rho=0.0)
        g = pd.concat([old, new[new.noise == noise]], ignore_index=True)
        acc = {}
        variants = {("fishr_ei", "original"): (g.method == "fishr_ei") & (g.rho == 0),
                    ("fishr_ei", "class"): (g.method == "class") & (g.rho == 0),
                    ("fishr_ei", "filter"): g.method == "fishr_ei",
                    ("fishr_ei", "filter + class"): g.method == "class",
                    ("true", "original"): g.method == "true"}
        for m in RIVALS:
            variants[(m, "original")] = (g.method == m) & (g.rho == 0)
            variants[(m, "filter")] = g.method == m
        for key, mask in variants.items():
            rho, setting, s = pick(g[mask])
            x = 100 * s.worst_group_acc
            acc[key] = x
            rows.append(dict(noise=noise, method=key[0], variant=key[1], rho=rho, setting=setting, mean=x.mean(), sd=x.std(), n=len(x)))
            per_seed += [dict(noise=noise, method=key[0], variant=key[1], seed=k, worst_group_acc=v) for k, v in x.items()]
        o = acc[("fishr_ei", "original")]
        for v in ("class", "filter", "filter + class"):
            a = acc[("fishr_ei", v)]
            tests.append(dict(family="primary", noise=noise, variant=v, against="Fishr-EI", diff=(a - o).mean(), wins=int((a > o).sum()), p=wil(a, o)))
            for m in RIVALS:
                b = acc[(m, "filter")]
                tests.append(dict(family="secondary", noise=noise, variant=v, against=m, diff=(a - b).mean(), wins=int((a > b).sum()), p=wil(a, b)))
    t = pd.DataFrame(tests)
    t["p_holm"] = np.nan
    for f, i in t.groupby("family").groups.items():
        t.loc[i, "p_holm"] = holm(t.loc[i, "p"])
    r = pd.DataFrame(rows)
    r.to_csv(EX / "repair" / "table.csv", index=False)
    t.to_csv(EX / "repair" / "tests.csv", index=False)
    pd.DataFrame(per_seed).to_csv(EX / "repair" / "per_seed.csv", index=False)
    prim = t[t.family == "primary"].set_index(["variant", "noise"])
    for v in ("class", "filter", "filter + class"):
        up = all(prim.loc[(v, n), "p_holm"] < 0.05 and prim.loc[(v, n), "diff"] > 0 for n in (0.05, 0.10))
        bad = prim.loc[(v, 0.0), "p_holm"] < 0.05 and prim.loc[(v, 0.0), "diff"] < 0
        print(f"repair '{v}' works: {up and not bad}")
    return r, t


def lam():
    d = pd.read_csv(EX / "cmnist_lambda.csv")
    s = pd.read_csv(ROOT / "results" / "cmnist" / "diag_sweep.csv")
    s = s[s.split.isin(d.split.unique())].assign(lam=d.lam.max())
    cols = ["noise", "seed", "split", "lam", "train_acc", "test_acc"]
    d = pd.concat([d[cols], s[cols]]).drop_duplicates(["noise", "seed", "split", "lam"])
    d["collapsed"] = d.train_acc < 0.6
    d.to_csv(EX / "cmnist_lambda_all.csv", index=False)
    return d.groupby(["noise", "split", "lam"]).agg(n=("seed", "nunique"), train=("train_acc", "mean"), test=("test_acc", "mean"),
                                                   sd=("test_acc", "std"), collapsed=("collapsed", "sum")).reset_index()


if __name__ == "__main__":
    pd.set_option("display.width", 200, "display.max_rows", 200)
    r, t = repair()
    print(r.round(1).to_string())
    print(t.round(4).to_string())
    print(lam().round(3).to_string())
