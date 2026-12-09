"""What Fishr-EI's criterion sees on Colored MNIST (tables and figure of section 8 of the report).

    python cmnist/mechanism.py        needs data/cmnist/ref_{0.05,0.25}_0.npz (cmnist/reference.py)

No training. Writes results/mechanism/cmnist_mechanism_{noise}.npz.
"""
import numpy as np

import splits
from common import ROOT
from grid_io import load_ref

OUT = ROOT / "results" / "mechanism"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for noise in (0.05, 0.25):
        ref = load_ref(noise, 0)
        G = ref["grads"].astype(np.float64)
        fit = ~ref["is_val"].astype(bool)
        q = splits.make_split("fishr_ei", ref, 0, {"fishr_ei": {"n_steps": 100, "lr": 0.0}}).astype(int)
        if q[fit].mean() > 0.5:
            q = 1 - q
        h = (G - G.mean(0)) ** 2
        flip, rng = ref["y"] != ref["digit_lt5"], np.random.default_rng(0)
        rows = np.concatenate([rng.permutation(np.where(fit & (q == g) & (flip == f))[0])[:120] for g in (1, 0) for f in (True, False)])
        cols = np.argsort(-h[fit].mean(0))[:40]
        np.savez_compressed(OUT / f"cmnist_mechanism_{noise}.npz", q=q.astype(np.int8), flip=flip,
                            err=ref["pred"] != ref["y"], r=G[:, -1].astype(np.float32), fit=fit, y=ref["y"], digit_lt5=ref["digit_lt5"],
                            color=ref["color"], true_env=ref["true_env"].astype(np.int8), group=ref["group"].astype(np.int8),
                            hsum=h.sum(1).astype(np.float32), heat_rows=rows, heat_cols=cols, heat=h[np.ix_(rows, cols)].astype(np.float32))
        print(f"noise {noise}: small group {100 * q[fit].mean():.1f}%")


if __name__ == "__main__":
    main()
