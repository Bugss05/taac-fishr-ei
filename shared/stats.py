"""Estatística do projeto: média com IC a 95%, Wilcoxon emparelhado por seed, Holm, gap closed.

Entrada: DataFrame no formato comum de results/raw/*.csv
    dataset, method, setting, seed, train_acc, test_acc, worst_group_acc, partition_purity
com `method` em {true, random, erm_errors, eiil, fishr_ei} (+ erm, erm_control no Waterbirds).

Correção de Holm: DUAS FAMÍLIAS separadas, dentro de cada dataset (ver `family_of`).
  principal   (decide a regra de sucesso): fishr_ei vs eiil e fishr_ei vs erm_errors, em cada
              `setting`. CMNIST: 3 ruídos x 2 = 6 testes. Waterbirds: 1 cenário x 2 = 2 testes.
  secundária  (exploratória, ver o notebook de testes): todas as outras comparações par-a-par entre métodos,
              com o seu próprio Holm. Não entra na decisão.
Misturar as duas famílias faria as comparações exploratórias gastar o alfa da principal.

Wilcoxon: bilateral, emparelhado por seed (scipy.stats.wilcoxon). Com n pares o menor p
bilateral possível é 2 / 2^n: n = 5 dá 0.0625 (nunca < 0.05); n = 10 dá 0.00195. Por isso o
Waterbirds usa 10 seeds, e `paired_wilcoxon_holm` avisa quando n é pequeno demais.
"""
from __future__ import annotations

import itertools
import warnings

import numpy as np
import pandas as pd
from scipy import stats as sps

__all__ = [
    "PRIMARY_REFERENCE", "PRIMARY_OPPONENTS", "ALPHA",
    "summary_ci", "summary_table", "min_possible_p", "holm", "family_of",
    "paired_wilcoxon_holm", "gap_closed", "gap_closed_table", "success_rule",
]

ALPHA = 0.05
PRIMARY_REFERENCE = "fishr_ei"
PRIMARY_OPPONENTS = ("eiil", "erm_errors")


# --------------------------------------------------------------------------- #
# média e IC
def summary_ci(values, confidence: float = 0.95) -> dict:
    """Média e IC a 95% (t de Student, n-1 graus de liberdade) de uma amostra de seeds.

    Devolve {"mean", "std", "ci_low", "ci_high", "half_width", "n"}. Com n < 2 o IC é NaN.
    """
    x = np.asarray(values, dtype=float).reshape(-1)
    x = x[np.isfinite(x)]
    n = x.size
    if n == 0:
        return dict(mean=np.nan, std=np.nan, ci_low=np.nan, ci_high=np.nan, half_width=np.nan, n=0)
    mean = float(x.mean())
    if n < 2:
        return dict(mean=mean, std=np.nan, ci_low=np.nan, ci_high=np.nan, half_width=np.nan, n=n)
    std = float(x.std(ddof=1))
    half = float(sps.t.ppf(0.5 + confidence / 2.0, n - 1) * std / np.sqrt(n))
    return dict(mean=mean, std=std, ci_low=mean - half, ci_high=mean + half, half_width=half, n=n)


def summary_table(df: pd.DataFrame, metrics=("test_acc", "worst_group_acc", "partition_purity"),
                  by=("dataset", "setting", "method")) -> pd.DataFrame:
    """Uma linha por (dataset, setting, method), com <metric>_mean e <metric>_ci (meia-largura)."""
    by = list(by)
    rows = []
    for key, g in df.groupby(by, sort=False, dropna=False):
        row = dict(zip(by, key if isinstance(key, tuple) else (key,)))
        for m in metrics:
            if m not in g or g[m].notna().sum() == 0:
                row[m + "_mean"], row[m + "_ci"], row[m + "_n"] = np.nan, np.nan, 0
                continue
            s = summary_ci(g[m].to_numpy())
            row[m + "_mean"], row[m + "_ci"], row[m + "_n"] = s["mean"], s["half_width"], s["n"]
        rows.append(row)
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- #
# Holm
def min_possible_p(n_pairs: int) -> float:
    """Menor p bilateral do Wilcoxon exato com n pares sem empates nem zeros: 2 / 2^n."""
    return 1.0 if n_pairs < 1 else min(1.0, 2.0 / 2.0 ** n_pairs)


def holm(pvalues) -> np.ndarray:
    """p-valores ajustados de Holm-Bonferroni (step-down), na ordem original.

    p_(k) ajustado = max_{j<=k} (m - j + 1) * p_(j), truncado a 1. NaN fica NaN e não conta
    para m.
    """
    p = np.asarray(pvalues, dtype=float).reshape(-1)
    out = np.full(p.shape, np.nan)
    ok = np.isfinite(p)
    m = int(ok.sum())
    if m == 0:
        return out
    idx = np.flatnonzero(ok)
    order = idx[np.argsort(p[idx], kind="stable")]
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        out[i] = min(1.0, running)
    return out


def family_of(method_a: str, method_b: str) -> str:
    """'primary' se o par é (fishr_ei, eiil) ou (fishr_ei, erm_errors); senão 'secondary'."""
    pair = {method_a, method_b}
    for opp in PRIMARY_OPPONENTS:
        if pair == {PRIMARY_REFERENCE, opp}:
            return "primary"
    return "secondary"


# --------------------------------------------------------------------------- #
# Wilcoxon emparelhado + Holm por família
def _paired(df, dataset, setting, metric, a, b):
    sub = df[(df["dataset"] == dataset) & (df["setting"] == setting)]
    pa = sub[sub["method"] == a].groupby("seed")[metric].mean()
    pb = sub[sub["method"] == b].groupby("seed")[metric].mean()
    both = pa.index.intersection(pb.index)
    va, vb = pa.loc[both].to_numpy(float), pb.loc[both].to_numpy(float)
    ok = np.isfinite(va) & np.isfinite(vb)  # seed falhada (NaN) sai do par, e n diz quantas ficaram
    return both.to_numpy()[ok], va[ok], vb[ok]


def _wilcoxon(a, b):
    d = a - b
    if d.size == 0 or np.all(d == 0):
        return np.nan, 1.0
    res = sps.wilcoxon(a, b, alternative="two-sided", method="auto")
    return float(res.statistic), float(res.pvalue)


def paired_wilcoxon_holm(df: pd.DataFrame, metric: str = "worst_group_acc", methods=None,
                         alpha: float = ALPHA, warn_small_n: bool = True) -> pd.DataFrame:
    """Wilcoxon emparelhado por seed entre métodos + Holm por (dataset, família).

    df      : formato comum (pode ter vários datasets; cada um tem as suas famílias).
    metric  : coluna a comparar ('worst_group_acc' no Waterbirds, 'test_acc' no CMNIST).
    methods : métodos considerados na família secundária (por defeito, todos os do df). A
              família principal só existe se fishr_ei e o adversário estiverem presentes.

    Devolve uma linha por comparação (a, b) com a, b ordenados para a ser o 'nosso' método
    quando o par é da família principal:
        dataset, setting, family, a, b, n, mean_a, mean_b, mean_diff (a-b), statistic,
        p, p_holm, significant (p_holm < alpha), a_better (significativo e mean_diff > 0),
        min_p (menor p possível com n pares)
    O Holm corre dentro de cada (dataset, family), por cima de todos os `setting`.
    """
    if metric not in df.columns:
        raise KeyError("coluna %r não existe" % metric)
    rows = []
    for dataset, dsub in df.groupby("dataset", sort=False):
        present = list(dict.fromkeys(dsub["method"]))
        pool = [m for m in (methods or present) if m in present]
        for setting in list(dict.fromkeys(dsub["setting"])):
            avail = set(dsub.loc[dsub["setting"] == setting, "method"])
            pairs = []
            for opp in PRIMARY_OPPONENTS:
                if PRIMARY_REFERENCE in avail and opp in avail:
                    pairs.append((PRIMARY_REFERENCE, opp))
            for x, y in itertools.combinations([m for m in pool if m in avail], 2):
                if family_of(x, y) == "secondary":
                    pairs.append((x, y))
            for a, b in pairs:
                seeds, va, vb = _paired(dsub, dataset, setting, metric, a, b)
                n = int(seeds.size)
                stat, p = _wilcoxon(va, vb)
                if warn_small_n and n and min_possible_p(n) >= alpha and family_of(a, b) == "primary":
                    warnings.warn("%s/%s: n=%d pares, menor p possível %.4f >= %.2f; nenhum teste "
                                  "pode ser significativo (precisa de mais seeds)"
                                  % (dataset, setting, n, min_possible_p(n), alpha))
                rows.append(dict(
                    dataset=dataset, setting=setting, family=family_of(a, b), a=a, b=b, n=n,
                    mean_a=float(va.mean()) if n else np.nan, mean_b=float(vb.mean()) if n else np.nan,
                    mean_diff=float((va - vb).mean()) if n else np.nan,
                    statistic=stat, p=p, min_p=min_possible_p(n)))
    out = pd.DataFrame(rows)
    if out.empty:
        return out.assign(p_holm=[], significant=[], a_better=[])
    out["p_holm"] = np.nan
    for _, idx in out.groupby(["dataset", "family"]).groups.items():
        out.loc[idx, "p_holm"] = holm(out.loc[idx, "p"].to_numpy())
    out["significant"] = out["p_holm"] < alpha
    out["a_better"] = out["significant"] & (out["mean_diff"] > 0)
    return out.sort_values(["dataset", "family", "setting", "a", "b"], ignore_index=True)


def success_rule(result: pd.DataFrame) -> pd.DataFrame:
    """Critério de sucesso pré-registado, por dataset: o Fishr-EI só 'funciona' se bate o EIIL
    E a divisão pelos erros, com p ajustado < 0.05, em TODOS os testes da família principal.
    Devolve dataset, n_tests, n_wins, works (bool). Não se muda depois de ver os resultados.
    """
    prim = result[(result["family"] == "primary") & (result["a"] == PRIMARY_REFERENCE)]
    rows = []
    for dataset, g in prim.groupby("dataset", sort=False):
        rows.append(dict(dataset=dataset, n_tests=len(g), n_wins=int(g["a_better"].sum()),
                         works=bool(len(g) > 0 and g["a_better"].all())))
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- #
# gap closed
def gap_closed(acc_ours, acc_random, acc_true):
    """G = (acc_nossa - acc_aleatória) / (acc_verdadeira - acc_aleatória).

    0 = tão mau como a divisão aleatória (chão), 1 = tão bom como a verdadeira (teto); pode
    sair de [0, 1]. Aceita escalares ou arrays. Denominador ~0 (teto = chão) dá NaN.
    """
    ours, rnd, tru = (np.asarray(v, dtype=float) for v in (acc_ours, acc_random, acc_true))
    den = tru - rnd
    with np.errstate(divide="ignore", invalid="ignore"):
        g = (ours - rnd) / den
    g = np.where(np.abs(den) < 1e-12, np.nan, g)
    return float(g) if g.ndim == 0 else g


def gap_closed_table(df: pd.DataFrame, metric: str = "worst_group_acc", n_boot: int = 2000,
                     seed: int = 0, ci: float = 0.95) -> pd.DataFrame:
    """G por (dataset, setting, method) a partir das médias, com IC por bootstrap sobre seeds.

    O bootstrap reamostra as seeds (as mesmas nos três métodos, por serem emparelhadas) e
    recalcula G; serve para responder se o G é robusto (o denominador pode ser pequeno).
    """
    rng = np.random.default_rng(seed)
    rows = []
    for (dataset, setting), g in df.groupby(["dataset", "setting"], sort=False):
        piv = g.pivot_table(index="seed", columns="method", values=metric, aggfunc="mean")
        if not {"true", "random"} <= set(piv.columns):
            continue
        for method in piv.columns:
            if method in ("true", "random"):
                continue
            sub = piv[[method, "random", "true"]].dropna()
            if sub.empty:
                continue
            m = sub.to_numpy()
            G = gap_closed(*m.mean(axis=0))
            boots = []
            for _ in range(n_boot):
                s = m[rng.integers(0, len(m), len(m))].mean(axis=0)
                boots.append(gap_closed(*s))
            boots = np.asarray(boots)
            boots = boots[np.isfinite(boots)]
            lo, hi = (np.percentile(boots, [100 * (1 - ci) / 2, 100 * (1 + ci) / 2])
                      if boots.size else (np.nan, np.nan))
            rows.append(dict(dataset=dataset, setting=setting, method=method, n=len(sub),
                             G=G, G_ci_low=float(lo), G_ci_high=float(hi)))
    return pd.DataFrame(rows)
