"""Registo dos datasets do estudo de ruído, leitura das features e ruído de etiqueta.

Dois tipos:
  binary     (atalho espúrio, worst-group): waterbirds, celebA, civilcomments
             features em data/feats/<nome>/{train,val,test}_{x,y,a}.npy, com a codificado de
             forma a que a == y seja "o atalho concorda"; grupos g = 2*y + a (g1, g2 minoritários).
             waterbirds aceita também data/waterbirds_feats/ (as features da grelha principal).
  domainbed  (o benchmark do artigo do Fishr, várias classes, sair um domínio): PACS, VLCS
             features em data/feats/<nome>/{x,y,d}.npy + domains.json.

Ruído: cada etiqueta de TREINO é trocada com probabilidade `noise`, gerador fixo por seed
(RandomState(7000 + seed)); a mesma seed troca os mesmos exemplos em todos os níveis (encaixado).
Em várias classes a etiqueta trocada é uma das outras, ao acaso. Validação e teste ficam limpos.

smoke=True: subamostra estratificada minúscula, para testar o pipeline em segundos.
"""
import json
import os
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
# pasta dos dados (downloads + features): TAAC_DATA se estiver definida (ex.: D:\taac_data), senão data/ do repo
DATA_ROOT = Path(os.environ["TAAC_DATA"]) if os.environ.get("TAAC_DATA") else ROOT / "data"
FEATS = DATA_ROOT / "feats"
DEV = "cuda" if torch.cuda.is_available() else "cpu"

DATASETS = {
    "waterbirds":    dict(kind="binary", spurious="fundo de água", target="pássaro aquático"),
    "celebA":        dict(kind="binary", spurious="não homem", target="cabelo loiro"),
    "civilcomments": dict(kind="binary", spurious="menciona identidade", target="tóxico"),
    "PACS":          dict(kind="domainbed"),
    "VLCS":          dict(kind="domainbed"),
}
SMOKE_PER_GROUP = {"train": 60, "val": 30, "test": 30}
SMOKE_PER_DOMAIN = 80


def feats_dir(name):
    if name == "waterbirds" and not (FEATS / name / "test_a.npy").exists():
        for old in (DATA_ROOT / "waterbirds_feats", ROOT / "data" / "waterbirds_feats"):
            if (old / "test_g.npy").exists():       # features da grelha principal
                return old
    return FEATS / name


def available(name):
    d = feats_dir(name)
    if DATASETS[name]["kind"] == "binary":
        return all((d / f"{s}_y.npy").exists() for s in ("train", "val", "test"))
    return (d / "d.npy").exists() and (d / "domains.json").exists()


def _flip(y, noise, seed, n_classes):
    rs = np.random.RandomState(7000 + int(seed))
    u, v = rs.rand(len(y)), rs.rand(len(y))
    flip = u < float(noise)
    if n_classes == 2:
        new = 1 - y
    else:
        new = (y + 1 + np.floor(v * (n_classes - 1)).astype(np.int64)) % n_classes
    return np.where(flip, new, y), flip


def _t(a, dtype=torch.float32):
    return torch.as_tensor(np.ascontiguousarray(a), dtype=dtype, device=DEV)


def _load_binary_split(d, split):
    x = np.load(d / f"{split}_x.npy", mmap_mode="r")
    y = np.load(d / f"{split}_y.npy").astype(np.int64)
    if (d / f"{split}_a.npy").exists():
        a = np.load(d / f"{split}_a.npy").astype(np.int64)
    else:                                   # formato de waterbirds/extract_features.py
        a = np.load(d / f"{split}_place.npy").astype(np.int64)
    return x, y, a


def _strat(groups, per, rs):
    idx = []
    for gv in np.unique(groups):
        w = np.where(groups == gv)[0]
        idx.append(rs.choice(w, min(per, len(w)), replace=False))
    return np.sort(np.concatenate(idx))


def load_binary(name, noise, seed, smoke=False):
    d = feats_dir(name)
    parts = {s: _load_binary_split(d, s) for s in ("train", "val", "test")}
    if smoke:
        rs = np.random.RandomState(99)
        for s, (x, y, a) in list(parts.items()):
            keep = _strat(2 * y + a, SMOKE_PER_GROUP[s], rs)
            parts[s] = (np.asarray(x[keep]), y[keep], a[keep])
    xtr, ytr_clean, atr = parts["train"]
    xtr = np.asarray(xtr, dtype=np.float32)
    mu, sd = xtr.mean(0), xtr.std(0) + 1e-6
    ytr, flip = _flip(ytr_clean, noise, seed, 2)
    D = dict(kind="binary", name=name, C=1, n_classes=2, noise=noise, seed=seed,
             Xtr=_t((xtr - mu) / sd), Ytr=_t(ytr), ytr=ytr, ytr_clean=ytr_clean, flip=flip,
             atr=atr, gtr=2 * ytr_clean + atr)
    for s, k in (("val", "va"), ("test", "te")):
        x, y, a = parts[s]
        D[f"X{k}"] = _t((np.asarray(x, dtype=np.float32) - mu) / sd)
        D[f"y{k}"], D[f"a{k}"], D[f"g{k}"] = y, a, 2 * y + a
    D["train_w"] = np.bincount(D["gtr"], minlength=4) / len(D["gtr"])
    D["dim"] = xtr.shape[1]
    return D


def domainbed_domains(name):
    return json.loads((feats_dir(name) / "domains.json").read_text())


def load_domainbed(name, test_domain, noise, seed, smoke=False, val_frac=0.2):
    """Treino = os outros domínios (80% treino / 20% validação, por seed), teste = test_domain."""
    d = feats_dir(name)
    x = np.load(d / "x.npy", mmap_mode="r")
    y = np.load(d / "y.npy").astype(np.int64)
    dom = np.load(d / "d.npy").astype(np.int64)
    n_classes = int(y.max()) + 1
    if smoke:
        keep = _strat(dom, SMOKE_PER_DOMAIN, np.random.RandomState(99))
        x, y, dom = np.asarray(x[keep]), y[keep], dom[keep]
    te = dom == test_domain
    tr_all = np.where(~te)[0]
    rs = np.random.RandomState(3000 + int(seed))
    perm = rs.permutation(tr_all)
    n_val = int(round(val_frac * len(perm)))
    va_idx, tr_idx = np.sort(perm[:n_val]), np.sort(perm[n_val:])
    xtr = np.asarray(x[tr_idx], dtype=np.float32)
    mu, sd = xtr.mean(0), xtr.std(0) + 1e-6
    ytr_clean = y[tr_idx]
    ytr, flip = _flip(ytr_clean, noise, seed, n_classes)
    others = sorted(set(np.unique(dom)) - {test_domain})
    env_true = np.searchsorted(others, dom[tr_idx])
    return dict(kind="domainbed", name=name, C=n_classes, n_classes=n_classes, noise=noise, seed=seed,
                test_domain=int(test_domain), Xtr=_t((xtr - mu) / sd), Ytr=_t(ytr, torch.long),
                ytr=ytr, ytr_clean=ytr_clean, flip=flip, env_true=env_true.astype(np.int64),
                Xva=_t((np.asarray(x[va_idx], dtype=np.float32) - mu) / sd), yva=y[va_idx],
                Xte=_t((np.asarray(x[te], dtype=np.float32) - mu) / sd), yte=y[te], dim=xtr.shape[1])
