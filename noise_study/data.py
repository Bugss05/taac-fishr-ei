"""Dados do estudo de ruído: features fixas da ResNet-50 + ruído de etiqueta injetado.

Datasets (todos com a convenção do Waterbirds, g = 2*y + a, em que a é o atributo espúrio
codificado de forma a que a == y seja o caso "o atalho concorda com a etiqueta"):
    waterbirds : y = pássaro aquático, a = fundo de água          (data/waterbirds_feats/)
    celebA     : y = cabelo loiro,     a = NÃO homem (1 - male)    (data/celebA_feats/)
Grupos minoritários = g1 e g2 (o atalho discorda), como em waterbirds/train_last_layer.py.

Ruído: cada etiqueta de TREINO é trocada com probabilidade `noise`, com um gerador fixo por
seed (RandomState(7000 + seed)), por isso o mesmo par (dataset, seed) troca sempre os mesmos
exemplos e as trocas ficam encaixadas entre níveis (o que é trocado a 0.05 também o é a 0.10).
Validação e teste ficam limpos (seleção e avaliação no worst-group limpo). Os grupos e a regra
dos ambientes verdadeiros usam os atributos (y limpo e a), que são observados.
"""
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
FEATS = {"waterbirds": ROOT / "data" / "waterbirds_feats", "celebA": ROOT / "data" / "celebA_feats"}
DATASETS = tuple(FEATS)
DEV = "cuda" if torch.cuda.is_available() else "cpu"


def _load(dataset, split):
    d = FEATS[dataset]
    x = np.load(d / f"{split}_x.npy")
    y = np.load(d / f"{split}_y.npy").astype(np.int64)
    g = np.load(d / f"{split}_g.npy").astype(np.int64)
    return x, y, g


def flip_mask(n, noise, seed):
    """Exemplos de treino cuja etiqueta é trocada. Encaixado entre níveis de ruído."""
    u = np.random.RandomState(7000 + int(seed)).rand(n)
    return u < float(noise)


def load_dataset(dataset, noise, seed):
    """dict com tensores padronizados (média/desvio do treino) e arrays numpy.

    ytr = etiquetas de treino COM ruído (as que o treino vê); ytr_clean = sem ruído.
    """
    if dataset not in FEATS:
        raise ValueError(f"dataset desconhecido: {dataset} (opções: {DATASETS})")
    xtr, ytr_clean, gtr = _load(dataset, "train")
    xva, yva, gva = _load(dataset, "val")
    xte, yte, gte = _load(dataset, "test")
    flip = flip_mask(len(ytr_clean), noise, seed)
    ytr = np.where(flip, 1 - ytr_clean, ytr_clean)
    mu, sd = xtr.mean(0), xtr.std(0) + 1e-6
    t = lambda a: torch.tensor(a, dtype=torch.float32, device=DEV)  # noqa: E731
    return dict(
        Xtr=t((xtr - mu) / sd), Xva=t((xva - mu) / sd), Xte=t((xte - mu) / sd),
        Ytr=t(ytr), Yva=t(yva), Yte=t(yte),
        ytr=ytr, ytr_clean=ytr_clean, flip=flip, yva=yva, yte=yte,
        gtr=gtr, gva=gva, gte=gte,
        train_w=np.bincount(gtr, minlength=4) / len(gtr),
    )


def check(dataset):
    """Resumo do que está em disco (usado por check_data.py)."""
    out = {}
    for split in ("train", "val", "test"):
        x, y, g = _load(dataset, split)
        assert len(x) == len(y) == len(g), f"{dataset}/{split}: tamanhos diferentes"
        assert np.isfinite(x).all(), f"{dataset}/{split}: features com NaN"
        out[split] = dict(n=len(y), dim=x.shape[1], groups=np.bincount(g, minlength=4).tolist())
    return out
