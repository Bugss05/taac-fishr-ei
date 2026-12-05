"""Exemplo de brincar linear (tipo Colored MNIST) para o Fishr-EI.

Reconstruído a 5 dez 2026. O original do Checkpoint 2 perdeu-se; este tem a mesma estrutura
mas outra parametrização, por isso NÃO reproduz os números do CP2 (0.93 a 0.94): dá 0.88 a 0.91.
Neste toy a forma pesa mais do que a cor a ruído baixo, e a divisão pelos erros fica abaixo do
trivial a ruído 0.05. Estrutura:
  y0  = classe "verdadeira" (forma), y = y0 trocada com prob. `noise` (ruído de etiqueta)
  cor = y trocada com prob. 0.1 (ambiente 1) ou 0.2 (ambiente 2)  -> a cor concorda 85%
  z   = [forma, cor, ruído...] com um pouco de ruído gaussiano
ERM = regressão logística; gradientes por exemplo da última camada (p - y) * [z, 1].
Grupo verdadeiro = a cor concorda com a etiqueta (85%) ou não (15%): pureza trivial 0.85.

Uso: python theory/toy/lin.py [--seeds 5]
"""
import argparse
import os
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from shared.fishr_ei import error_split, infer_envs, partition_purity, spurious_agreement  # noqa: E402


def make_toy(noise, n_per_env=25000, n_noise_dims=8, seed=0):
    rng = np.random.default_rng(seed)
    zs, ys, cs = [], [], []
    for p_color in (0.1, 0.2):
        y0 = rng.integers(0, 2, n_per_env)
        y = np.where(rng.random(n_per_env) < noise, 1 - y0, y0)
        c = np.where(rng.random(n_per_env) < p_color, 1 - y, y)
        shape = (2 * y0 - 1) + 0.3 * rng.standard_normal(n_per_env)
        color = (2 * c - 1) + 0.1 * rng.standard_normal(n_per_env)
        extra = rng.standard_normal((n_per_env, n_noise_dims))
        zs.append(np.column_stack([shape, color, extra]))
        ys.append(y)
        cs.append(c)
    return np.vstack(zs), np.concatenate(ys), np.concatenate(cs)


def reference_grads(z, y):
    clf = LogisticRegression(C=1e4, max_iter=2000).fit(z, y)
    p = clf.predict_proba(z)[:, 1]
    zb = np.column_stack([z, np.ones(len(z))])
    grads = (p - y)[:, None] * zb
    return grads, (p > 0.5).astype(np.int8), clf.coef_.ravel()


def run(noise, seed):
    z, y, c = make_toy(noise, seed=seed)
    grads, pred, coef = reference_grads(z, y)
    true_grp = spurious_agreement(y, c)
    _, split, info = infer_envs(grads, y, n_steps=100, seed=seed, return_info=True)
    err = error_split(pred, y)
    return {
        "noise": noise, "seed": seed,
        "w_shape": coef[0], "w_color": coef[1],
        "purity_fishr_ei": partition_purity(split, true_grp),
        "purity_errors": partition_purity(err, true_grp),
        "agree_fishr_ei_errors": partition_purity(split, err),
        "min_group": info["min_group_fraction"],
        "trivial": max(true_grp.mean(), 1 - true_grp.mean()),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    args = ap.parse_args()
    print("ruído  w_forma w_cor  pureza_FishrEI  pureza_erros  concord.  grupo_mín  trivial")
    for noise in (0.05, 0.10, 0.15, 0.20, 0.25):
        rows = [run(noise, s) for s in range(args.seeds)]
        m = {k: np.mean([r[k] for r in rows]) for k in rows[0]}
        sd = np.std([r["purity_fishr_ei"] for r in rows])
        print("%.2f   %6.2f %6.2f   %.3f ± %.3f   %.3f         %.3f     %.3f      %.3f" % (
            noise, m["w_shape"], m["w_color"], m["purity_fishr_ei"], sd, m["purity_errors"],
            m["agree_fishr_ei_errors"], m["min_group"], m["trivial"]))
