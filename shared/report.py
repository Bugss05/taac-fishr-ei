"""Tabelas e figuras do notebook final (notebooks/TAAC_FishrEI_final.ipynb). Só lê o formato comum dos CSV."""
from __future__ import annotations

import numpy as np
import pandas as pd

from shared import stats

# métrica de decisão por dataset (a que entra no Wilcoxon e na regra de sucesso)
METRIC = {"cmnist": "test_acc", "waterbirds": "worst_group_acc"}
ORDER = ["erm", "erm_control", "random", "erm_errors", "eiil", "fishr_ei", "true"]
LABEL = {"erm": "ERM (referência)", "erm_control": "ERM controlo (passo 300)",
         "random": "Fishr, divisão aleatória", "erm_errors": "Fishr, erros do ERM",
         "eiil": "Fishr, EIIL", "fishr_ei": "Fishr, Fishr-EI (nossa)", "true": "Fishr, ambientes verdadeiros"}
COLOR = {"erm": "#888888", "erm_control": "#bbbbbb", "random": "#d62728", "erm_errors": "#ff7f0e",
         "eiil": "#9467bd", "fishr_ei": "#1f77b4", "true": "#2ca02c"}


def run_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Wilcoxon + Holm (duas famílias) por dataset, com a métrica de decisão de cada um."""
    parts = []
    for dataset, sub in df.groupby("dataset", sort=False):
        parts.append(stats.paired_wilcoxon_holm(sub, metric=METRIC.get(dataset, "test_acc")))
    out = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    out["metric"] = out["dataset"].map(lambda d: METRIC.get(d, "test_acc"))
    return out


def _p_vs_ours(res: pd.DataFrame, dataset: str, setting: str, method: str):
    if method == stats.PRIMARY_REFERENCE:
        return np.nan, ""
    r = res[(res["dataset"] == dataset) & (res["setting"] == setting) &
            (((res["a"] == stats.PRIMARY_REFERENCE) & (res["b"] == method)) |
             ((res["b"] == stats.PRIMARY_REFERENCE) & (res["a"] == method)))]
    if r.empty:
        return np.nan, ""
    r = r.iloc[0]
    return float(r["p_holm"]), ("principal" if r["family"] == "primary" else "secundária")


def final_table(df: pd.DataFrame, res: pd.DataFrame, dataset: str) -> pd.DataFrame:
    """Tabela final por dataset: método, exatidão, worst-group, pureza, G, p ajustado.

    p_holm = p ajustado de (Fishr-EI vs o método da linha), na métrica de decisão do dataset e na
    família indicada (principal: eiil, erm_errors; secundária: o resto). G usa a mesma métrica.
    """
    sub = df[df["dataset"] == dataset]
    metric = METRIC.get(dataset, "test_acc")
    summ = stats.summary_table(sub)
    g = stats.gap_closed_table(sub, metric=metric)
    rows = []
    for _, r in summ.iterrows():
        # G só faz sentido para o Fishr treinado numa divisão (chão = random, teto = true)
        gr = g[(g["setting"] == r["setting"]) & (g["method"] == r["method"]) &
               (~g["method"].isin(["erm", "erm_control"]))]
        p, fam = _p_vs_ours(res, dataset, r["setting"], r["method"])
        rows.append({
            "setting": r["setting"], "método": LABEL.get(r["method"], r["method"]), "_m": r["method"],
            "exatidão": "%.3f ± %.3f" % (r["test_acc_mean"], r["test_acc_ci"]),
            "worst-group": ("%.3f ± %.3f" % (r["worst_group_acc_mean"], r["worst_group_acc_ci"])
                            if r["worst_group_acc_n"] else "-"),
            "pureza": ("%.3f" % r["partition_purity_mean"]) if r["partition_purity_n"] else "-",
            "G": ("%.2f" % gr["G"].iloc[0]) if len(gr) else "-",
            "p ajustado": ("%.4f" % p) if np.isfinite(p) else "-", "família": fam,
            "n": int(r["test_acc_n"])})
    t = pd.DataFrame(rows)
    t["_o"] = t["_m"].map({m: i for i, m in enumerate(ORDER)}).fillna(99)
    t["_s"] = pd.to_numeric(t["setting"], errors="coerce")
    return t.sort_values(["_s", "setting", "_o"]).drop(columns=["_m", "_o", "_s"]).reset_index(drop=True)


def plot_bars(df, dataset, metric, ax, title=None):
    import matplotlib.pyplot as plt  # noqa: F401
    sub = df[df["dataset"] == dataset]
    methods = [m for m in ORDER if m in set(sub["method"])]
    for i, m in enumerate(methods):
        s = stats.summary_ci(sub.loc[sub["method"] == m, metric].to_numpy())
        ax.bar(i, s["mean"], yerr=s["half_width"] if np.isfinite(s["half_width"]) else 0, capsize=4,
               color=COLOR.get(m, "#444444"))
        ax.text(i, 0.01, "n=%d" % s["n"], ha="center", va="bottom", fontsize=7, color="white")
    ax.set_xticks(range(len(methods)))
    ax.set_xticklabels([LABEL.get(m, m).replace("Fishr, ", "").replace(" (", "\n(") for m in methods],
                       rotation=30, ha="right", fontsize=8)
    ax.set_ylabel(metric)
    ax.set_title(title or "%s, %s (média, IC 95%%)" % (dataset, metric))
    ax.set_ylim(0, 1)


def plot_lines_vs_noise(df, ax, metric="test_acc"):
    sub = df[df["dataset"] == "cmnist"].copy()
    sub["_x"] = pd.to_numeric(sub["setting"], errors="coerce")
    for m in [m for m in ORDER if m in set(sub["method"])]:
        xs, mu, hw = [], [], []
        for x, g in sub[sub["method"] == m].groupby("_x"):
            s = stats.summary_ci(g[metric].to_numpy())
            xs.append(x); mu.append(s["mean"]); hw.append(s["half_width"])
        mu, hw = np.array(mu), np.nan_to_num(np.array(hw))
        ax.plot(xs, mu, marker="o", label=LABEL.get(m, m), color=COLOR.get(m))
        ax.fill_between(xs, mu - hw, mu + hw, alpha=0.15, color=COLOR.get(m))
    ax.set_xlabel("ruído de etiqueta"); ax.set_ylabel(metric)
    ax.set_title("Colored MNIST: exatidão de teste vs ruído (IC 95%)")
    ax.legend(fontsize=7)


def lambda0_control(raw: pd.DataFrame, ctrl: pd.DataFrame, metric: str = "worst_group_acc") -> pd.DataFrame:
    """Efeito da penalização por divisão: Fishr (λ escolhido) vs o mesmo treino com λ=0.

    ctrl = results/controls/waterbirds_lambda0.csv (l2 escolhido na validação por divisão).
    Wilcoxon emparelhado por seed; Holm sobre as divisões (5 testes, uma família própria).
    """
    from scipy import stats as sps
    best = (ctrl.groupby(["method", "setting"]).val_wga.mean().reset_index()
            .sort_values("val_wga").groupby("method").tail(1))
    rows = []
    for m, s in zip(best["method"], best["setting"]):
        z = ctrl[(ctrl.method == m) & (ctrl.setting == s)].set_index("seed")
        p = raw[(raw.dataset == "waterbirds") & (raw.method == m)].set_index("seed")
        idx = z.index.intersection(p.index)
        d = (p.loc[idx, metric] - z.loc[idx, metric]).dropna()
        pv = float(sps.wilcoxon(p.loc[d.index, metric], z.loc[d.index, metric]).pvalue) if len(d) else np.nan
        rows.append({"divisão": m, "λ=0": z.loc[idx, metric].mean(), "com penalização": p.loc[idx, metric].mean(),
                     "efeito da penalização": d.mean(), "seeds a favor": "%d/%d" % ((d > 0).sum(), len(d)),
                     "p": pv, "l2 (λ=0)": s.split("l2=")[1], "exatidão λ=0": z.loc[idx, "test_acc"].mean()})
    out = pd.DataFrame(rows)
    out["p ajustado"] = stats.holm(out["p"].to_numpy())
    out["_o"] = out["divisão"].map({m: i for i, m in enumerate(ORDER)})
    return out.sort_values("_o").drop(columns="_o").reset_index(drop=True)
