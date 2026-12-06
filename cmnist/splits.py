"""As 5 divisões do treino, a partir do .npz do ERM de referência.

  true        ambientes do benchmark (teto)
  random      metades baralhadas (chão)
  erm_errors  acertos vs erros do ERM de referência (shared.fishr_ei.error_split)
  eiil        maximização do IRMv1 sobre o ERM de referência (como ecreager/eiil)
  fishr_ei    shared.fishr_ei.infer_envs sobre os gradientes por exemplo

As divisões são calculadas sobre todos os exemplos de treino (incluindo a
validação); o Fishr só treina nos que não são de validação.

error_split e partition_purity vêm de shared/fishr_ei.py (Afonso). Enquanto esse
ficheiro não existir, usam-se as versões locais abaixo, com a mesma definição,
e aparece um aviso. fishr_ei não tem substituto: sem shared/fishr_ei.py essa
divisão é saltada.
"""
import sys
import warnings

import numpy as np
import torch

from common import ROOT

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from shared import fishr_ei as _shared
except ImportError:
    _shared = None

# Valores por defeito do repo do EIIL (split_data_opt): 10 000 passos, lr 1e-3.
EIIL_DEFAULT = {"n_steps": 10000, "lr": 1e-3}


def shared_available():
    return _shared is not None and hasattr(_shared, "infer_envs")


def _warn_fallback(name):
    warnings.warn("shared/fishr_ei.py sem %s: a usar a versão local de cmnist/splits.py" % name)


# --------------------------------------------------------------------------- #
def true_split(ref):
    return ref["true_env"].astype(np.int8)


def random_split(ref, seed):
    n = len(ref["y"])
    perm = np.random.RandomState(10_000 + int(seed)).permutation(n)
    split = np.zeros(n, dtype=np.int8)
    split[perm[n // 2:]] = 1
    return split


def erm_errors_split(ref):
    if _shared is not None and hasattr(_shared, "error_split"):
        return _as_hard(_shared.error_split(ref["pred"], ref["y"]))
    _warn_fallback("error_split")
    return (ref["pred"] != ref["y"]).astype(np.int8)


def eiil_infer(logits, y, n_steps=10000, lr=1e-3, seed=0, device=None):
    """EIIL (Creager et al. 2021), igual a split_data_opt do repo oficial.

    Maximiza a média das penalizações IRMv1 dos dois ambientes suaves com o
    modelo de referência fixo. A derivada da BCE(s * logit, y) em s = 1 é
    (sigmoid(logit) - y) * logit, por isso a penalização calcula-se em forma
    fechada em vez de com autograd.grad em cada passo (mesmo resultado).
    Devolve (q, divisão dura); ambiente 0 = q > 0.5, como no original.
    """
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    logits = torch.as_tensor(logits, dtype=torch.float32, device=device).reshape(-1)
    y = torch.as_tensor(y, dtype=torch.float32, device=device).reshape(-1)
    dloss_dscale = (torch.sigmoid(logits) - y) * logits
    generator = torch.Generator().manual_seed(int(seed))
    env_w = torch.randn(len(logits), generator=generator).to(device).requires_grad_()
    optimizer = torch.optim.Adam([env_w], lr=lr)
    for _ in range(int(n_steps)):
        q = env_w.sigmoid()
        penalty_a = (dloss_dscale * q).mean().pow(2)
        penalty_b = (dloss_dscale * (1 - q)).mean().pow(2)
        loss = -torch.stack([penalty_a, penalty_b]).mean()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    q = env_w.sigmoid().detach().cpu().numpy()
    return q, (q <= 0.5).astype(np.int8)


def eiil_split(ref, seed, n_steps, lr):
    return eiil_infer(ref["logits"], ref["y"], n_steps=n_steps, lr=lr, seed=seed)[1]


def fishr_ei_split(ref, seed, n_steps, lr):
    if not shared_available():
        raise RuntimeError("shared/fishr_ei.py (infer_envs) ainda não existe")
    out = _shared.infer_envs(ref["grads"], ref["y"].astype(np.float32),
                             n_steps=n_steps, lr=lr, seed=seed)
    return _as_hard(out)


def _as_hard(out):
    """Aceita a divisão dura, q, ou (q, divisão) e devolve int8 0/1."""
    if isinstance(out, (tuple, list)):
        out = out[-1]
    if torch.is_tensor(out):
        out = out.detach().cpu().numpy()
    out = np.asarray(out).reshape(-1)
    if out.dtype == bool or np.isin(out, (0, 1)).all():
        return out.astype(np.int8)
    return (out > 0.5).astype(np.int8)  # q suave


def partition_purity(split, group):
    """Fração de exemplos bem agrupados, com a melhor correspondência de rótulos."""
    if _shared is not None and hasattr(_shared, "partition_purity"):
        return float(_shared.partition_purity(np.asarray(split), np.asarray(group)))
    _warn_fallback("partition_purity")
    split = np.asarray(split).astype(bool)
    group = np.asarray(group).astype(bool)
    direct = float(np.mean(split == group))
    return max(direct, 1.0 - direct)


def make_split(name, ref, seed, inference_hp=None):
    """Divisão `name` sobre todos os exemplos de treino do .npz."""
    inference_hp = inference_hp or {}
    if name == "true":
        return true_split(ref)
    if name == "random":
        return random_split(ref, seed)
    if name == "erm_errors":
        return erm_errors_split(ref)
    if name == "eiil":
        hp = dict(EIIL_DEFAULT, **inference_hp.get("eiil", {}))
        return eiil_split(ref, seed, hp["n_steps"], hp["lr"])
    if name == "fishr_ei":
        hp = inference_hp.get("fishr_ei")
        if hp is None:
            raise RuntimeError("faltam os hiperparâmetros do fishr_ei; correr select_inference.py")
        return fishr_ei_split(ref, seed, hp["n_steps"], hp["lr"])
    raise ValueError(name)


def split_stats(split, is_val):
    """Tamanhos e frações dos grupos no treino (sem validação)."""
    train = split[~is_val]
    n1 = int(train.sum())
    n0 = int(len(train) - n1)
    frac_min = min(n0, n1) / max(1, len(train))
    return {"n_env0": n0, "n_env1": n1, "min_group_fraction": frac_min}
