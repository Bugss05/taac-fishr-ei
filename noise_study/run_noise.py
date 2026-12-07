"""Grelha do estudo de ruído: Fishr sobre 5 divisões do treino, num dataset com ruído de etiqueta.

Mesmo protocolo de waterbirds/run_grid.py (é o que deu os resultados principais), com duas
diferenças: o dataset é escolhido (waterbirds, celebA) e as etiquetas de treino são trocadas com
probabilidade --noise (data.py). Validação e teste ficam limpos.

Por (dataset, ruído) e por seed:
  1. ERM de referência (regressão logística na última camada) com as etiquetas com ruído;
     l2 escolhido na validação, média das seeds (como waterbirds/reference.py).
  2. Divisões: true, random, erm_errors, eiil (candidatos de inferência), fishr_ei.
  3. Fishr sobre cada divisão, grelha lambda x l2; escolha por worst-group da validação.
Diagnóstico por divisão: tamanho dos grupos, pureza contra o atalho e, sobretudo, a taxa de
etiquetas trocadas em cada grupo (o mecanismo de falha visto no Colored MNIST).

Saídas em results/noise_study/<dataset>_noise<η>/ :
    grid_val.csv, diagnostics.csv, selected_hparams.json, final.csv, manifest.json
Cada seed é gravada logo que acaba; --resume salta as seeds já feitas.

    python noise_study/run_noise.py --dataset waterbirds --noise 0.10
    python noise_study/run_noise.py --dataset celebA --noise 0 --resume
    python noise_study/run_noise.py --dataset waterbirds --noise 0.25 --quick    # teste do pipeline
"""
import argparse
import itertools
import json
import platform
import subprocess
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from noise_study.data import DATASETS, DEV, load_dataset  # noqa: E402
from shared.fishr_ei import error_split, infer_envs, partition_purity, spurious_agreement  # noqa: E402
from waterbirds.eiil import eiil_split  # noqa: E402
from waterbirds.train_last_layer import make_envs, train_one  # noqa: E402

SEEDS = list(range(10))
EIIL_CANDIDATES = [(2000, 1e-2), (10000, 1e-3)]
LAMBDAS = [1e2, 1e3, 1e4, 1e5, 1e6]
L2S = [1e-3, 1e-2, 1e-1]
REF_L2S = [1e-4, 1e-3, 1e-2, 1e-1]


# ----------------------------------------------------------------------------- utilitários
def git_commit():
    try:
        c = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
        dirty = subprocess.call(["git", "diff", "--quiet"], cwd=ROOT) != 0
        return c + ("-dirty" if dirty else "")
    except Exception:
        return "?"


@torch.no_grad()
def predict(X, w, b):
    return ((X @ w + b) > 0).long().cpu().numpy().astype(np.int8)


def group_acc(pred, y, g):
    c = (pred == y).astype(float)
    return np.array([c[g == k].mean() if (g == k).any() else np.nan for k in range(4)]), float(c.mean())


def evaluate(D, w, b):
    te_g, te_unw = group_acc(predict(D["Xte"], w, b), D["yte"], D["gte"])
    va_g, _ = group_acc(predict(D["Xva"], w, b), D["yva"], D["gva"])
    ptr = predict(D["Xtr"], w, b)
    return dict(train_acc=float((ptr == D["ytr"]).mean()),               # contra as etiquetas com ruído
                train_acc_clean=float((ptr == D["ytr_clean"]).mean()),   # contra as etiquetas limpas
                test_acc=float(np.nansum(te_g * D["train_w"])),           # convenção do README do Waterbirds
                worst_group_acc=float(np.nanmin(te_g)), val_wga=float(np.nanmin(va_g)),
                test_acc_unweighted=te_unw, **{f"test_g{k}": float(te_g[k]) for k in range(4)})


def per_example_grads(X, y, w, b):
    r = (torch.sigmoid(X @ w + b) - y)[:, None]
    return torch.cat([r * X, r], dim=1)


def split_diag(split, D):
    """Composição de uma divisão: g1 = grupo mais pequeno."""
    s = split.astype(np.int8)
    if s.mean() > 0.5:
        s = 1 - s
    flip, agree = D["flip"], spurious_agreement(D["ytr_clean"], D["gtr"] % 2)
    ok = 0 < s.sum() < len(s)
    out = dict(frac_small=float(s.mean()), failed=not ok)
    if ok:
        out.update(
            purity=float(partition_purity(s, agree)),
            flip_rate_small=float(flip[s == 1].mean()), flip_rate_large=float(flip[s == 0].mean()),
            share_of_flipped_in_small=float(s[flip].mean()) if flip.any() else np.nan,
            minority_rate_small=float((agree[s == 1] == 0).mean()),
            minority_rate_large=float((agree[s == 0] == 0).mean()))
    return out


# ----------------------------------------------------------------------------- passos
def references(dataset, noise, seeds, steps, bs, lr, log):
    """ERM de referência por seed, l2 escolhido na validação limpa (média das seeds)."""
    models, val = {}, {l2: [] for l2 in REF_L2S}
    for seed in seeds:
        D = load_dataset(dataset, noise, seed)
        env = torch.tensor(make_envs(D["gtr"], seed, "random", 0.9), device=DEV)   # ignorado no ERM
        for l2 in REF_L2S:
            w, b = train_one(D["Xtr"], D["Ytr"], env, "erm", 0.0, l2, seed, steps, 300, bs, lr)
            va_g, _ = group_acc(predict(D["Xva"], w, b), D["yva"], D["gva"])
            val[l2].append(float(np.nanmin(va_g)))
            models[(seed, l2)] = (w, b)
    best = max(REF_L2S, key=lambda l: np.mean(val[l]))
    log(f"ERM de referência: l2 escolhido = {best:g} " +
        str({f"{k:g}": round(float(np.mean(v)), 3) for k, v in val.items()}))
    return {s: models[(s, best)] for s in seeds}, best


def run_seed(dataset, noise, seed, ref, ref_l2, args, log):
    D = load_dataset(dataset, noise, seed)
    w0, b0 = ref
    grads = per_example_grads(D["Xtr"], D["Ytr"], w0, b0).cpu().numpy().astype(np.float32)
    pred = predict(D["Xtr"], w0, b0)
    theta = torch.cat([w0, b0.reshape(1)]).cpu().numpy().astype(np.float32)
    rows, diag = [], []
    base = dict(dataset=dataset, noise=noise, seed=seed)
    rows.append(dict(base, method="erm", setting=f"l2={ref_l2:g}", infer="", **evaluate(D, w0, b0)))

    splits = {"true": (make_envs(D["gtr"], seed, "true", 0.9), ""),
              "random": (make_envs(D["gtr"], seed, "random", 0.9), ""),
              "erm_errors": (error_split(pred, D["ytr"]), "")}
    t0 = time.time()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        _, s, info = infer_envs(grads, D["ytr"], n_steps=100, seed=seed, return_info=True)
    splits["fishr_ei"] = (s, "")
    log(f"  seed {seed}: fishr_ei inferido em {time.time() - t0:.0f}s (grupo pequeno {min(s.mean(), 1 - s.mean()):.3f})")
    for steps, lr in args.eiil_candidates:
        s, _ = eiil_split(grads, theta, steps, lr, seed, DEV)
        splits[f"eiil|steps={steps},lr={lr:g}"] = (s, f"steps={steps},lr={lr:g}")
    del grads

    errs = error_split(pred, D["ytr"])
    for key, (split, infer) in splits.items():
        method = key.split("|")[0]
        split = np.asarray(split).astype(np.int8)
        dg = split_diag(split, D)
        dg.update(agree_with_erm_errors=float(max((split == errs).mean(), (split != errs).mean())))
        diag.append(dict(base, method=method, infer=infer, **dg))
        env = torch.tensor(split.astype(np.int64), device=DEV)
        for lam, l2 in itertools.product(args.lambdas, args.l2s):
            setting = f"lambda={lam:g},l2={l2:g}"
            if dg["failed"]:
                rows.append(dict(base, method=method, setting=setting, infer=infer))
                continue
            w, b = train_one(D["Xtr"], D["Ytr"], env, "fishr", lam, l2, seed, args.steps,
                             args.anneal, args.bs, args.lr)
            rows.append(dict(base, method=method, setting=setting, infer=infer,
                             partition_purity=dg.get("purity", np.nan), **evaluate(D, w, b)))
    return rows, diag


def select(grid):
    chosen = {}
    for method, g in grid.groupby("method"):
        st = g.groupby(["infer", "setting"], dropna=False)["val_wga"].agg(["mean", "count"])
        st = st[st["count"] == st["count"].max()].dropna()
        if not len(st):
            continue
        infer, setting = st["mean"].idxmax()
        chosen[method] = dict(infer="" if pd.isna(infer) else infer, setting=setting,
                              val_wga_mean=float(st["mean"].max()))
    return chosen


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, choices=DATASETS)
    ap.add_argument("--noise", type=float, required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=SEEDS)
    ap.add_argument("--steps", type=int, default=1000)
    ap.add_argument("--anneal", type=int, default=300)
    ap.add_argument("--bs", type=int, default=256)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--lambdas", type=float, nargs="+", default=LAMBDAS)
    ap.add_argument("--l2s", type=float, nargs="+", default=L2S)
    ap.add_argument("--eiil", choices=["both", "long"], default="both",
                    help="candidatos de inferência do EIIL: os dois do Waterbirds, ou só (10000, 1e-3)")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--quick", action="store_true", help="2 seeds, grelha mínima: só para testar")
    ap.add_argument("--allow-cpu", action="store_true")
    args = ap.parse_args()
    args.eiil_candidates = EIIL_CANDIDATES if args.eiil == "both" else [(10000, 1e-3)]
    if args.quick:
        args.seeds, args.lambdas, args.l2s = args.seeds[:2], [1e3], [1e-2]
        args.steps, args.anneal, args.eiil_candidates = 200, 60, [(200, 1e-2)]
    if sys.platform == "win32":   # impede o Windows de suspender enquanto este processo corre
        try:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
        except Exception:
            pass
    if DEV != "cuda" and not args.allow_cpu:
        sys.exit("Sem GPU visível para o PyTorch (torch.cuda.is_available() = False). "
                 "Ativa o ambiente com o PyTorch ROCm ou usa --allow-cpu.")

    tag = f"{args.dataset}_noise{args.noise:.2f}" + ("_quick" if args.quick else "")
    out = ROOT / "results" / "noise_study" / tag
    out.mkdir(parents=True, exist_ok=True)
    logf = open(out / "run.log", "a", encoding="utf-8")

    def log(msg):
        line = time.strftime("%H:%M:%S ") + msg
        print(line, flush=True)
        logf.write(line + "\n"); logf.flush()

    manifest = dict(dataset=args.dataset, noise=args.noise, seeds=args.seeds, steps=args.steps,
                    anneal=args.anneal, bs=args.bs, lr=args.lr, lambdas=args.lambdas, l2s=args.l2s,
                    eiil_candidates=args.eiil_candidates, ref_l2s=REF_L2S, device=DEV,
                    gpu=torch.cuda.get_device_name(0) if DEV == "cuda" else "",
                    torch=torch.__version__, hip=getattr(torch.version, "hip", None) or "",
                    python=platform.python_version(), commit=git_commit(),
                    command=" ".join(sys.argv), started=time.strftime("%Y-%m-%d %H:%M:%S"))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    log(f"=== {tag} | {manifest['gpu'] or DEV} | commit {manifest['commit']}")

    gpath, dpath = out / "grid_val.csv", out / "diagnostics.csv"
    grid = pd.read_csv(gpath) if args.resume and gpath.exists() else pd.DataFrame()
    diag = pd.read_csv(dpath) if args.resume and dpath.exists() else pd.DataFrame()
    done = set(grid["seed"]) if len(grid) else set()
    todo = [s for s in args.seeds if s not in done]
    if todo:
        t0 = time.time()
        refs, ref_l2 = references(args.dataset, args.noise, args.seeds, args.steps, args.bs, args.lr, log)
        log(f"referências feitas em {time.time() - t0:.0f}s")
        for seed in todo:
            t0 = time.time()
            rows, d = run_seed(args.dataset, args.noise, seed, refs[seed], ref_l2, args, log)
            grid = pd.concat([grid, pd.DataFrame(rows)], ignore_index=True)
            diag = pd.concat([diag, pd.DataFrame(d)], ignore_index=True)
            grid.to_csv(gpath, index=False); diag.to_csv(dpath, index=False)
            log(f"[seed {seed}] feita em {time.time() - t0:.0f}s")
    else:
        log("todas as seeds já feitas")

    grid = grid[grid["seed"].isin(args.seeds)]
    chosen = select(grid)
    (out / "selected_hparams.json").write_text(json.dumps(chosen, indent=2, ensure_ascii=False))
    final = []
    for method, c in chosen.items():
        g = grid[(grid["method"] == method) & (grid["setting"] == c["setting"]) &
                 (grid["infer"].fillna("") == c["infer"])]
        final.append(g)
        log(f"selecionado {method:10s} {c['infer']:18s} {c['setting']:20s} "
            f"val_wga={c['val_wga_mean']:.3f} test_wga={g['worst_group_acc'].mean():.3f}")
    pd.concat(final).to_csv(out / "final.csv", index=False)
    manifest["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    log(f"escrito: {out / 'final.csv'}")


if __name__ == "__main__":
    main()
