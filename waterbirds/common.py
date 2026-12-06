"""Dados padronizados e utilitários partilhados por reference.py, run_grid.py e xai_surrogate.py."""
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from waterbirds.train_last_layer import DEV, load, make_envs, train_one  # noqa: E402,F401

REF_DIR = ROOT / "data" / "waterbirds"        # fora do git (data/*)
GROUP_NAMES = {0: "terra/terra", 1: "terra/água (min.)", 2: "água/terra (min.)", 3: "água/água"}


def load_all():
    """Features padronizadas com média/desvio do TREINO. Devolve dict de tensores e arrays."""
    xtr, ytr, gtr = load("train")
    xva, yva, gva = load("val")
    xte, yte, gte = load("test")
    mu, sd = xtr.mean(0), xtr.std(0) + 1e-6
    t = lambda a: torch.tensor(a, dtype=torch.float32, device=DEV)  # noqa: E731
    return dict(
        Xtr=t((xtr - mu) / sd), Xva=t((xva - mu) / sd), Xte=t((xte - mu) / sd),
        Ytr=t(ytr), Yva=t(yva), Yte=t(yte),
        ytr=ytr, yva=yva, yte=yte, gtr=gtr, gva=gva, gte=gte,
        train_w=np.bincount(gtr, minlength=4) / len(gtr),
    )


def per_example_grads(X, y, w, b):
    """Gradiente da perda por exemplo na última camada, forma fechada: (p - y) * [x, 1]. (N, d+1)."""
    r = (torch.sigmoid(X @ w + b) - y)[:, None]
    return torch.cat([r * X, r], dim=1)


@torch.no_grad()
def predict(X, w, b):
    return ((X @ w + b) > 0).long().cpu().numpy().astype(np.int8)


def group_accuracies(pred, y, g):
    """Exatidão por grupo (4,) e exatidão global."""
    correct = (pred == y).astype(float)
    return np.array([correct[g == k].mean() for k in range(4)]), float(correct.mean())


def agreement(y, g):
    """1 se o fundo concorda com o pássaro (grupos g0 e g3, maioritários); 0 caso contrário.
    g = 2*y + place, logo place = g % 2. É o 'ambiente verdadeiro' binário contra o qual se
    mede a pureza (shared.fishr_ei.spurious_agreement(y, place))."""
    from shared.fishr_ei import spurious_agreement
    return spurious_agreement(y, g % 2)
