"""Exemplo de brincar linear (tipo Colored MNIST) para o Fishr-EI.

Dois cenários:
  --variant cp2   (por defeito) o toy do Checkpoint 2, recuperado do histórico a 5 dez 2026:
                  forma = (2*y0 - 1) + N(0, 1), cor = +-1 exata, z = [forma, cor, 1],
                  10 000 exemplos por ambiente, regressão logística sem regularização.
                  O ERM apoia-se mais na cor do que na forma (como no Colored MNIST).
                  Reproduz os números do CP2: pureza 0.925 a 0.944.
  --variant forma_forte  variante mais difícil: forma com ruído 0.3, cor com ruído 0.1,
                  8 dimensões de ruído, 25 000 por ambiente. Com ruído baixo o ERM apoia-se
                  mais na forma do que na cor (o regime em que o EIIL falha).

Em ambos:
  y0  = classe "verdadeira" (forma), y = y0 trocada com prob. `noise` (ruído de etiqueta)
  cor = y trocada com prob. 0.1 (ambiente 1) ou 0.2 (ambiente 2): a cor concorda 85%
  gradientes por exemplo da última camada: (p - y) * z
  grupo verdadeiro = a cor concorda com a etiqueta (85%) ou não (15%): pureza trivial 0.85.

Uso: python theory/toy/lin.py [--variant cp2|forma_forte] [--seeds 5]
"""
import argparse
import os
import sys

import numpy as np
from scipy.optimize import minimize

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from shared.fishr_ei import error_split, infer_envs, partition_purity, spurious_agreement  # noqa: E402

VARIANTS = {
    "cp2": dict(n_per_env=10000, shape_sd=1.0, color_sd=0.0, n_noise_dims=0),
    "forma_forte": dict(n_per_env=25000, shape_sd=0.3, color_sd=0.1, n_noise_dims=8),
}


def sigmoid(t):
    return 1.0 / (1.0 + np.exp(-t))


def make_toy(noise, n_per_env, shape_sd, color_sd, n_noise_dims, seed=0):
    rng = np.random.default_rng(seed)
    zs, ys, cs = [], [], []
    for p_color in (0.1, 0.2):
        y0 = rng.integers(0, 2, n_per_env)
        y = np.where(rng.random(n_per_env) < noise, 1 - y0, y0)
        c = np.where(rng.random(n_per_env) < p_color, 1 - y, y)
        shape = (2 * y0 - 1) + shape_sd * rng.standard_normal(n_per_env)
        color = (2 * c - 1) + color_sd * rng.standard_normal(n_per_env)
        extra = rng.standard_normal((n_per_env, n_noise_dims))
        zs.append(np.column_stack([shape, color, extra, np.ones(n_per_env)]))
        ys.append(y)
        cs.append(c)
    return np.vstack(zs), np.concatenate(ys).astype(float), np.concatenate(cs)


def fit_logreg(z, y):
    """Regressão logística sem regularização (L-BFGS), como no toy do CP2."""
    def f(w):
        p = sigmoid(z @ w)
        loss = -np.mean(y * np.log(p + 1e-12) + (1 - y) * np.log(1 - p + 1e-12))
        return loss, z.T @ (p - y) / len(y)
    return minimize(f, np.zeros(z.shape[1]), jac=True, method="L-BFGS-B").x


def run(noise, seed, variant):
    z, y, c = make_toy(noise, seed=seed, **VARIANTS[variant])
    w = fit_logreg(z, y)
    p = sigmoid(z @ w)
    grads = (p - y)[:, None] * z
    true_grp = spurious_agreement(y.astype(int), c)
    _, split, info = infer_envs(grads, y, n_steps=100, seed=seed, return_info=True)
    err = error_split(p, y.astype(int))
    return {
        "w_shape": w[0], "w_color": w[1],
        "purity_fishr_ei": partition_purity(split, true_grp),
        "purity_errors": partition_purity(err, true_grp),
        "agree_fishr_ei_errors": partition_purity(split, err),
        "min_group": info["min_group_fraction"],
        "trivial": max(true_grp.mean(), 1 - true_grp.mean()),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=sorted(VARIANTS), default="cp2")
    ap.add_argument("--seeds", type=int, default=5)
    args = ap.parse_args()
    print("variante:", args.variant, VARIANTS[args.variant])
    print("ruído  w_forma w_cor  pureza_FishrEI  pureza_erros  concord.  grupo_mín  trivial")
    for noise in (0.05, 0.10, 0.15, 0.20, 0.25):
        rows = [run(noise, s + 1, args.variant) for s in range(args.seeds)]
        m = {k: np.mean([r[k] for r in rows]) for k in rows[0]}
        sd = np.std([r["purity_fishr_ei"] for r in rows])
        print("%.2f   %6.2f %6.2f   %.3f ± %.3f   %.3f         %.3f     %.3f      %.3f" % (
            noise, m["w_shape"], m["w_color"], m["purity_fishr_ei"], sd, m["purity_errors"],
            m["agree_fishr_ei_errors"], m["min_group"], m["trivial"]))
