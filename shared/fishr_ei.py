"""Fishr-EI: inferência de 2 ambientes com o critério de segunda ordem do Fishr.

Formulação (versão centrada, a única que apresentamos):

    g_i  = gradiente da perda do exemplo i na última camada do ERM de referência (d números)
    h_i  = (g_i - mean_j g_j) ** 2                 coordenada a coordenada, h_i >= 0
    h~_i = h_i - mean_j h_j                        logo sum_i h~_i = 0
    D(q) = (2 / N) * sum_i q_i h~_i                q_i em {0, 1}
    q*   = argmax_q ||D(q)||^2

Porque é bem posta:
  * tudo num grupo (q = 0 ou q = 1) dá D = 0, por isso não degenera sem termo de equilíbrio;
  * D(1 - q) = -D(q): trocar os nomes dos grupos não muda o objetivo;
  * ||D(q)||^2 é convexa em q, logo o máximo no cubo [0,1]^N está num vértice (divisão 0/1).

Leitura (útil nas perguntas). Com pi_A = n_A/N, pi_B = 1 - pi_A e m_A, m_B as médias de h_i
em cada grupo:
    D(q) = 2 pi_A pi_B (m_A - m_B)                 (termo de equilíbrio implícito pi_A pi_B)
    m_A  = v_A + (g_bar_A - g_bar)^2               (h centrado pela média GLOBAL, não do grupo)
    m_A - m_B = (v_A - v_B) + (pi_B - pi_A) (g_bar_A - g_bar_B)^2
Ou seja: o critério compara variâncias por ambiente (o que o Fishr penaliza) mais um termo de
diferença de médias que se anula em divisões equilibradas. Não é "só segunda ordem".

Procura (subida por linearização, monótona):
  com u fixo, o melhor A é {i : u . h~_i > 0}; depois u <- sum_{i in A} h~_i.
  Cada passo não diminui o objetivo. Vários recomeços; fica o de maior objetivo.

Funções exportadas (interface fixa do plano; ver cmnist/splits.py):
  infer_envs(grads, y, n_steps, lr, seed)  -> (q, split)
  error_split(pred, y)                     -> split (1 = o ERM errou)
  partition_purity(split, true_env)        -> fração bem agrupada, melhor correspondência de rótulos
  spurious_agreement(y, attr)              -> 1 se o atributo espúrio concorda com a etiqueta
  fishr_ei_objective(h_tilde, split)       -> ||D(q)||^2

Só depende de numpy. Aceita tensores torch (convertidos com .detach().cpu().numpy()).
"""
from __future__ import annotations

import warnings

import numpy as np

__all__ = [
    "infer_envs",
    "error_split",
    "partition_purity",
    "spurious_agreement",
    "centered_contributions",
    "fishr_ei_objective",
]


# --------------------------------------------------------------------------- #
# utilitários
def _to_numpy(x, dtype=None):
    if hasattr(x, "detach"):  # torch.Tensor
        x = x.detach().cpu().numpy()
    x = np.asarray(x)
    return x.astype(dtype) if dtype is not None else x


def _as_binary(v, name):
    v = _to_numpy(v).reshape(-1)
    if v.dtype == bool:
        return v.astype(np.int8)
    vals = np.unique(v)
    if not np.all(np.isin(vals, (0, 1))):
        raise ValueError("%s tem de ser binário (0/1); valores encontrados: %s" % (name, vals[:10]))
    return v.astype(np.int8)


# --------------------------------------------------------------------------- #
# núcleo
def centered_contributions(grads, standardize=False, dtype=np.float64):
    """h~_i = (g_i - g_bar)^2 - mean_j (g_j - g_bar)^2, matriz N x d.

    standardize=True divide cada coordenada de g pelo seu desvio-padrão antes de
    elevar ao quadrado (mitigação para coordenadas com escalas muito diferentes;
    desligado por defeito, que é a formulação apresentada).
    """
    g = _to_numpy(grads, dtype)
    if g.ndim != 2:
        raise ValueError("grads tem de ser N x d; recebi forma %s" % (g.shape,))
    if not np.all(np.isfinite(g)):
        raise ValueError("grads tem NaN ou infinito")
    g = g - g.mean(axis=0, keepdims=True)
    if standardize:
        sd = g.std(axis=0, keepdims=True)
        g = g / np.where(sd > 0, sd, 1.0)
    h = g * g
    return h - h.mean(axis=0, keepdims=True)


def fishr_ei_objective(h_tilde, split):
    """||D(q)||^2 com D(q) = (2/N) sum_i q_i h~_i."""
    h_tilde = _to_numpy(h_tilde)
    q = _to_numpy(split, np.float64).reshape(-1)
    n = h_tilde.shape[0]
    d = (2.0 / n) * (q @ h_tilde)
    return float(d @ d)


def _ascent(h_tilde, a, n_steps):
    """Alternância a partir da divisão a (bool). Devolve (a, objetivo, passos, convergiu)."""
    n = h_tilde.shape[0]
    obj = fishr_ei_objective(h_tilde, a)
    for step in range(1, n_steps + 1):
        u = a.astype(h_tilde.dtype) @ h_tilde
        if not np.any(u):  # grupo vazio ou tudo num grupo: D = 0, ponto fixo
            return a, obj, step, True
        new_a = (h_tilde @ u) > 0
        new_obj = fishr_ei_objective(h_tilde, new_a)
        if np.array_equal(new_a, a):
            return a, obj, step, True
        # a subida é monótona em aritmética exata; tolerância só para arredondamento
        if new_obj < obj - 1e-12 * abs(obj):
            warnings.warn("fishr_ei: objetivo desceu (%.3e -> %.3e); a parar" % (obj, new_obj))
            return a, obj, step, False
        a, obj = new_a, new_obj
    return a, obj, n_steps, False


def _initial_splits(h_tilde, n_restarts, rng):
    """Recomeço 0: direção principal de H~ (iteração de potência). Restantes: u aleatório."""
    n, d = h_tilde.shape
    starts = []
    v = rng.standard_normal(d)
    for _ in range(50):
        w = h_tilde.T @ (h_tilde @ v)
        nrm = np.linalg.norm(w)
        if nrm == 0:
            break
        v = w / nrm
    starts.append((h_tilde @ v) > 0)
    for _ in range(max(0, n_restarts - 1)):
        u = rng.standard_normal(d)
        starts.append((h_tilde @ u) > 0)
    return starts


def infer_envs(grads, y=None, n_steps=100, lr=None, seed=0, n_restarts=20,
               standardize=False, min_group_fraction=0.05, return_info=False):
    """Infere 2 ambientes maximizando ||(2/N) sum_i q_i h~_i||^2.

    Parâmetros
    ----------
    grads : (N, d) gradientes por exemplo da última camada no ERM de referência
            (os mesmos que o Fishr usa; no CMNIST d = 391 com o viés).
    y     : etiquetas. Não entram no objetivo (o critério só vê os gradientes, que já
            contêm (p_i - y_i)); aceites para a interface ser igual à do EIIL.
    n_steps : máximo de passos de alternância por recomeço (converge em poucos).
    lr    : ignorado. A procura é combinatória (não há passo de gradiente); o argumento
            existe só para compatibilidade com cmnist/select_inference.py. Consequência: o
            Fishr-EI não tem hiperparâmetros de inferência a escolher; correr a seleção com
            um só candidato (ex.: --fishr-ei-steps 100 --fishr-ei-lrs 0).
    seed  : semente dos recomeços aleatórios.
    n_restarts : número de recomeços (o 1.º é a direção principal de H~); 20 por defeito.
    standardize : ver centered_contributions.
    min_group_fraction : abaixo disto emite aviso de colapso (não altera a divisão).
    return_info : se True devolve também um dicionário de diagnóstico.

    Devolve
    -------
    q     : (N,) float32 em {0., 1.}   (o ótimo é um vértice, por isso q é já duro)
    split : (N,) int8, 1 = grupo A = exemplos cuja contribuição para a variância está acima
            da média na direção encontrada; 0 = grupo B.
    info  : (opcional) objetivo, passos, convergência, tamanho dos grupos.
    """
    del lr  # ver docstring: sem efeito
    n_steps = int(n_steps)
    if n_steps < 1:
        raise ValueError("n_steps tem de ser >= 1")
    h_tilde = centered_contributions(grads, standardize=standardize)
    n = h_tilde.shape[0]
    if y is not None and _to_numpy(y).reshape(-1).shape[0] != n:
        raise ValueError("y e grads têm números de exemplos diferentes")
    rng = np.random.default_rng(seed)

    best = None
    for k, a0 in enumerate(_initial_splits(h_tilde, n_restarts, rng)):
        a, obj, steps, conv = _ascent(h_tilde, a0, n_steps)
        # tolerância relativa: os gradientes podem ser muito pequenos (escala de 1/N)
        if best is None or obj > best[1] * (1.0 + 1e-12):
            best = (a, obj, steps, conv, k)
    a, obj, steps, conv, k = best

    split = a.astype(np.int8)
    frac = float(split.mean()) if n else 0.0
    min_frac = min(frac, 1.0 - frac)
    if min_frac < min_group_fraction:
        warnings.warn("fishr_ei: grupo com %.1f%% dos exemplos (< %.0f%%): possível colapso"
                      % (100 * min_frac, 100 * min_group_fraction))
    q = split.astype(np.float32)
    if return_info:
        info = {"objective": obj, "steps": steps, "converged": conv, "best_restart": k,
                "n_restarts": n_restarts, "fraction_group_1": frac, "min_group_fraction": min_frac}
        return q, split, info
    return q, split


# --------------------------------------------------------------------------- #
# baseline e métricas
def error_split(pred, y):
    """Divisão pelos erros do ERM de referência (tipo JTT): 1 = errou, 0 = acertou.

    pred pode ser a classe prevista (0/1), a probabilidade da classe 1 (corta em 0.5) ou,
    se tiver valores fora de [0, 1], logits (corta em 0, com aviso).
    """
    p = _to_numpy(pred).reshape(-1)
    y = _as_binary(y, "y")
    if p.shape[0] != y.shape[0]:
        raise ValueError("pred e y têm tamanhos diferentes")
    if p.dtype == bool or np.all(np.isin(np.unique(p), (0, 1))):
        hard = p.astype(np.int8)
    else:
        pf = p.astype(np.float64)
        if pf.min() < 0 or pf.max() > 1:
            warnings.warn("error_split: pred fora de [0,1], tratado como logits (corte em 0)")
            hard = (pf > 0).astype(np.int8)
        else:
            hard = (pf > 0.5).astype(np.int8)
    return (hard != y).astype(np.int8)


def partition_purity(split, true_env):
    """Fração de exemplos no grupo certo, com a melhor correspondência de rótulos.

    Para 2 grupos: max(mean(split == true), mean(split != true)). Vai de 0.5 a 1; a
    referência trivial é a fração do grupo maior (tudo num grupo).
    true_env tem de ser binário: no Waterbirds usar spurious_agreement(y, fundo), não os
    4 grupos.
    """
    s = _as_binary(split, "split")
    t = _as_binary(true_env, "true_env")
    if s.shape[0] != t.shape[0]:
        raise ValueError("split e true_env têm tamanhos diferentes")
    direct = float(np.mean(s == t))
    return max(direct, 1.0 - direct)


def spurious_agreement(y, attr):
    """1 se o atributo espúrio concorda com a etiqueta (grupo maioritário), 0 se não.

    CMNIST: attr = cor. Waterbirds: attr = fundo (água/terra) codificado como a classe
    que costuma acompanhar (fundo de água = 1 se pássaro aquático = 1).
    """
    y = _as_binary(y, "y")
    a = _as_binary(attr, "attr")
    if y.shape[0] != a.shape[0]:
        raise ValueError("y e attr têm tamanhos diferentes")
    return (y == a).astype(np.int8)
