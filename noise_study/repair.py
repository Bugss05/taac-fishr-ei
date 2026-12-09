"""Experiment 1 (theory/protocol_extra_experiments.md): can Fishr-EI be repaired? Waterbirds.

    python -m noise_study.repair --out results/extra/repair        (needs TAAC_DATA)

rho = 0 rows of the original splits are read from results/noise_study (same code and grid);
only the repairs and the filtered rivals are trained here. Resumes per (noise, seed).
"""
import argparse
import json
import logging
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

from noise_study import run_job as rj
from noise_study.datasets import DEV
from noise_study.trainer import per_example_grads, predict, train_batched
from shared.fishr_ei import infer_envs
from waterbirds.eiil import eiil_split
from waterbirds.train_last_layer import make_envs

NS = rj.ROOT / "results" / "noise_study"
RHOS = (0.05, 0.10, 0.25)


def small_is_one(s):
    s = np.asarray(s).astype(np.int8)
    return 1 - s if s.mean() > 0.5 else s


def infer_by_class(grads, y, seed):
    out = np.zeros(len(y), np.int8)
    for c in np.unique(y):
        m = y == c
        out[m] = small_is_one(infer_envs(grads[m], None, n_steps=100, seed=seed)[1])
    return out


def grads_of(X, Y, w, b):
    g, th = per_example_grads(X, Y, w, b, 1)
    return g.float().cpu().numpy(), th.float().cpu().numpy()


def subset(D, keep):
    """The fields that diag_split reads, restricted to the kept examples."""
    return dict(kind="binary", flip=D["flip"][keep], ytr_clean=D["ytr_clean"][keep], atr=D["atr"][keep])


def run_seed(noise, seed, ref, ref_l2, eiil_hp, args):
    D = rj.load("waterbirds", noise, seed, args.smoke)
    X, Y, w, b = D["Xtr"], D["Ytr"], *ref
    base = dict(dataset="waterbirds", noise=noise, seed=seed)
    cfg = [(lam, l2) for lam in rj.LAMBDAS for l2 in rj.L2S]
    rows, diag = [], []

    def record(method, rho, W, B, ok, settings):
        Ptr, Pva, Pte = (predict(D[k], W, B, 1) for k in ("Xtr", "Xva", "Xte"))
        for k, s in enumerate(settings):
            if ok[k]:
                rows.append(dict(base, method=method, rho=rho, setting=s, **rj.metrics(D, Ptr, Pva, Pte, k)))

    def fishr(method, rho, split, Xs, Ys, Dsub, errs):
        dg = rj.diag_split(split, Dsub, errs)
        diag.append(dict(base, method=method, rho=rho, **dg))
        if dg.get("failed") or dg["n_envs"] < 2:
            return
        W, B, ok = train_batched(Xs, Ys, np.asarray(split), [c[0] for c in cfg], [c[1] for c in cfg], seed,
                                 args.steps, args.anneal, 256, 1e-3, 1)
        record(method, rho, W, B, ok, [f"lambda={a:g},l2={c:g}" for a, c in cfg])

    # rho = 0: only the class-wise repair is new
    pred = predict(X, w[None], b[None], 1)[0]
    g, _ = grads_of(X, Y, w, b)
    fishr("class", 0.0, infer_by_class(g, D["ytr"], seed), X, Y, D, (pred != D["ytr"]).astype(np.int8))
    del g

    loss = F.binary_cross_entropy_with_logits(X @ w + b, Y, reduction="none").cpu().numpy()
    order = np.argsort(-loss, kind="stable")
    n = len(order)
    for rho in RHOS:
        keep = np.ones(n, bool)
        keep[order[:int(round(rho * n))]] = False
        ix = torch.as_tensor(np.where(keep)[0], device=DEV)
        Xs, Ys, ys, Ds = X[ix], Y[ix], D["ytr"][keep], subset(D, keep)
        mino = D["ytr_clean"] != D["atr"]
        W, B, ok = train_batched(Xs, Ys, np.zeros(len(ys), int), [0.0] * 4, rj.REF_L2S, seed, args.steps, args.anneal,
                                 256, 1e-3, 1, method="erm")
        record("erm", rho, W, B, ok, [f"l2={v:g}" for v in rj.REF_L2S])
        k = rj.REF_L2S.index(ref_l2)
        wr, br = W[k], B[k]
        errs = (predict(Xs, wr[None], br[None], 1)[0] != ys).astype(np.int8)
        g, th = grads_of(Xs, Ys, wr, br)
        splits = {
            "random": make_envs(np.zeros(len(ys), int), seed, "random", 0.9),
            "erm_errors": errs,
            "eiil": eiil_split(g, th, eiil_hp[0], eiil_hp[1], seed, DEV)[0],
            "fishr_ei": infer_envs(g, None, n_steps=100, seed=seed)[1],
            "class": infer_by_class(g, ys, seed),
        }
        del g
        diag.append(dict(base, method="filter", rho=rho, flips_removed=float((~keep)[D["flip"]].mean()) if D["flip"].any() else np.nan,
                         minority_removed=float((~keep)[mino].mean()), flips_left=float(D["flip"][keep].mean())))
        for m, s in splits.items():
            fishr(m, rho, s, Xs, Ys, Ds, errs)
    return rows, diag


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--noises", type=float, nargs="+", default=[0.0, 0.05, 0.10, 0.25])
    ap.add_argument("--seeds", type=int, nargs="+", default=list(range(10)))
    ap.add_argument("--steps", type=int, default=1000)
    ap.add_argument("--anneal", type=int, default=300)
    ap.add_argument("--out", default="results/extra/repair")
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    if args.smoke:
        args.steps, args.anneal = 60, 20
    out = rj.ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    rj.setup_logging(out / "run.log", False)
    log = logging.getLogger("job")
    gp, dp = out / "grid.csv", out / "diagnostics.csv"
    grid = pd.read_csv(gp) if gp.exists() else pd.DataFrame()
    diag = pd.read_csv(dp) if dp.exists() else pd.DataFrame()
    t0 = time.time()
    (out / "manifest.json").write_text(json.dumps(dict(vars(args), gpu=torch.cuda.get_device_name(0) if DEV == "cuda" else "cpu",
                                       torch=torch.__version__, rhos=RHOS, started=time.strftime("%Y-%m-%d %H:%M:%S")), indent=2))
    for noise in args.noises:
        done = set(grid[grid.noise == noise].seed) if len(grid) else set()
        todo = [s for s in args.seeds if s not in done]
        if not todo:
            continue
        # l2 of the reference chosen over ALL seeds, as in the noise study
        refs, ref_l2 = rj.references("waterbirds", noise, args.seeds, args_ref(args), None)
        infer = json.loads((NS / f"waterbirds_noise{noise:.2f}" / "selected_hparams.json").read_text())["None"]["eiil"]["infer"]
        steps, lr = (x.split("=")[1] for x in infer.split(","))
        eiil_hp = (100 if args.smoke else int(steps), float(lr))
        for seed in todo:
            t = time.time()
            r, d = run_seed(noise, seed, refs[seed], ref_l2, eiil_hp, args)
            grid = pd.concat([grid, pd.DataFrame(r)], ignore_index=True)
            diag = pd.concat([diag, pd.DataFrame(d)], ignore_index=True)
            rj.atomic_csv(grid, gp)
            rj.atomic_csv(diag, dp)
            log.info(f"noise {noise:.2f} seed {seed}: {time.time() - t:.0f}s  | total {(time.time() - t0) / 60:.1f} min")
    log.info("done")


def args_ref(a):
    return argparse.Namespace(smoke=a.smoke, steps=a.steps, anneal=a.anneal, bs=256, lr=1e-3)


if __name__ == "__main__":
    main()
