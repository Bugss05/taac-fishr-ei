"""Experiment 2 (theory/protocol_extra_experiments.md): Fishr's lambda on Colored MNIST.

    python cmnist/lambda_sweep.py --ref-dir <folder with ref_*.npz>

Same data, reference models, splits and training code as cmnist/diag_sweep.py; only the penalty
weight changes (lambda = 0: no penalty at any step). Resumes per (noise, seed, split, lambda).
"""
import argparse
import sys
import time
from pathlib import Path

import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "cmnist"), str(ROOT)]
import common  # noqa: E402
import splits  # noqa: E402
from diag_sweep import composition  # noqa: E402
from grid_io import check_ref_matches, load_ref  # noqa: E402

PAPER = common.FISHR_HP["penalty_weight"]
KEY = ["noise", "seed", "split", "lam"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--noises", type=float, nargs="+", default=[0.05, 0.25])
    ap.add_argument("--seeds", type=int, nargs="+", default=list(range(10)))
    ap.add_argument("--splits", nargs="+", default=["fishr_ei", "erm_errors", "ideal_cor", "eiil", "true"])
    ap.add_argument("--lams", type=float, nargs="+", default=[0, 1e2, 1e3, 1e4, PAPER])
    ap.add_argument("--ref-dir", required=True)
    ap.add_argument("--out", default="results/extra/cmnist_lambda.csv")
    ap.add_argument("--steps", type=int, default=None)
    a = ap.parse_args()
    import grid_io
    grid_io.ref_path = lambda noise, seed: Path(a.ref_dir) / ("ref_%.2f_%d.npz" % (noise, seed))
    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = pd.read_csv(out).to_dict("records") if out.exists() else []
    done = {tuple(r[k] for k in KEY) for r in rows}
    device, t0 = common.get_device(), time.time()
    for seed in a.seeds:                      # seeds first: an interrupted run is still paired
        for noise in a.noises:
            ref = load_ref(noise, seed)
            data = common.make_data(noise, seed, None, device)
            check_ref_matches(ref, data)
            fit = ~ref["is_val"].astype(bool)
            ft = torch.as_tensor(fit, device=device)
            tr, te = data["train"], data["test"]
            for name in a.splits:
                s = (1 - ref["group"].astype(int)) if name == "ideal_cor" else \
                    splits.make_split(name, ref, seed, {"fishr_ei": {"n_steps": 100, "lr": 0.0}}).astype(int)
                comp = composition(s, ref, fit)
                for lam in a.lams:
                    if (noise, seed, name, lam) in done:
                        continue
                    t = time.time()
                    hp = {"penalty_weight": lam, **({"steps": a.steps} if a.steps else {})}
                    _, m = common.train_fishr(tr["x"][ft], tr["y"][ft], torch.as_tensor(s, dtype=torch.float32, device=device)[ft],
                                              te["x"], te["y"], seed=seed, hp=hp, use_penalty=lam > 0)
                    rows.append(dict(noise=noise, seed=seed, split=name, lam=lam, train_acc=m["train_acc"], test_acc=m["test_acc"],
                                     seconds=round(time.time() - t, 1), **comp))
                    pd.DataFrame(rows).to_csv(out, index=False)
            print(f"seed {seed} noise {noise}: {(time.time() - t0) / 60:.1f} min", flush=True)
    print("done")


if __name__ == "__main__":
    main()
