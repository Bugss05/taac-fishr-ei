"""ERM de referência por seed (passo 1 do Fishr-EI e do EIIL, e base da divisão por erros).

Para cada seed treina uma regressão logística (última camada) sobre as features fixas da
ResNet-50, no treino todo, e guarda em data/waterbirds/ref_{seed}.npz (fora do git):
    grads  (n, d+1) float32   gradiente por exemplo (p - y) * [x, 1]  (forma fechada)
    pred   (n,) int8          classe prevista no treino
    prob   (n,) float32
    y, group, place, true_env (n,)   true_env = fundo concorda com o pássaro (g0, g3)
    theta  (d+1,)             [w, b]
    + exatidões por grupo na validação e no teste, l2, seed.

l2 do ERM de referência: escolhido na VALIDAÇÃO (maior worst-group médio nas seeds); o teste
nunca entra. Escreve também data/waterbirds/ref_config.json.

    python waterbirds/reference.py                 # 10 seeds
    python waterbirds/reference.py --seeds 0 1 --l2s 1e-3
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared.seeds import SEEDS_WATERBIRDS  # noqa: E402
from waterbirds.common import (DEV, REF_DIR, agreement, group_accuracies, load_all,  # noqa: E402
                               make_envs, per_example_grads, predict, train_one)


def train_reference(D, seed, l2, steps=1000, bs=256, lr=1e-3):
    env = torch.tensor(make_envs(D["gtr"], seed, "random", 0.9), device=DEV)  # ignorado no ERM
    return train_one(D["Xtr"], D["Ytr"], env, "erm", 0.0, l2, seed, steps, 300, bs, lr)


def save_reference(D, seed, l2, w, b, steps=1000):
    REF_DIR.mkdir(parents=True, exist_ok=True)
    g = per_example_grads(D["Xtr"], D["Ytr"], w, b).cpu().numpy().astype(np.float32)
    prob = torch.sigmoid(D["Xtr"] @ w + b).cpu().numpy().astype(np.float32)
    theta = torch.cat([w, b.reshape(1)]).cpu().numpy().astype(np.float32)
    va_g, _ = group_accuracies(predict(D["Xva"], w, b), D["yva"], D["gva"])
    te_g, _ = group_accuracies(predict(D["Xte"], w, b), D["yte"], D["gte"])
    path = REF_DIR / f"ref_{seed}.npz"
    np.savez(path, grads=g, pred=(prob > 0.5).astype(np.int8), prob=prob,
             y=D["ytr"].astype(np.int8), group=D["gtr"].astype(np.int8),
             place=(D["gtr"] % 2).astype(np.int8), true_env=agreement(D["ytr"], D["gtr"]),
             theta=theta, val_group_acc=va_g, test_group_acc=te_g, l2=l2, seed=seed, steps=steps)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=SEEDS_WATERBIRDS)
    ap.add_argument("--l2s", type=float, nargs="+", default=[1e-4, 1e-3, 1e-2, 1e-1])
    ap.add_argument("--steps", type=int, default=1000)
    args = ap.parse_args()

    D = load_all()
    val = {l2: [] for l2 in args.l2s}
    models = {}
    for l2 in args.l2s:
        for seed in args.seeds:
            w, b = train_reference(D, seed, l2, args.steps)
            va_g, _ = group_accuracies(predict(D["Xva"], w, b), D["yva"], D["gva"])
            val[l2].append(float(va_g.min()))
            models[(l2, seed)] = (w, b)
        print(f"l2={l2:g}: val worst-group médio = {np.mean(val[l2]):.3f}", flush=True)
    best = max(args.l2s, key=lambda l: np.mean(val[l]))
    print(f"l2 escolhido (validação): {best:g}")
    for seed in args.seeds:
        w, b = models[(best, seed)]
        p = save_reference(D, seed, best, w, b, args.steps)
        n_err = int((np.load(p)["pred"] != D["ytr"]).sum())
        print(f"  seed {seed}: {p.name}, erros no treino = {n_err} ({100 * n_err / len(D['ytr']):.2f}%)")
    (REF_DIR / "ref_config.json").write_text(json.dumps(
        dict(l2=best, steps=args.steps, seeds=list(args.seeds),
             val_wga_by_l2={str(k): float(np.mean(v)) for k, v in val.items()}), indent=2))


if __name__ == "__main__":
    main()
