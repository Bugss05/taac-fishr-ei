"""Figuras e tabela do Colored MNIST a partir de results/raw/cmnist.csv.

  results/figures/cmnist_test_acc_vs_noise.{png,pdf}   exatidão de teste vs ruído,
                                                       uma linha por divisão, IC a 95%
  results/figures/cmnist_purity_vs_noise.{png,pdf}     pureza da partição vs ruído
  results/figures/cmnist_table.md                      média ± IC por célula e G

As linhas true (teto) e random (chão) são de referência: cinzentas e a
tracejado. As três divisões inferidas têm cor própria; legenda à direita.
A estatística inferencial (Wilcoxon + Holm) fica no shared/stats.py do Diogo.
"""
import sys

import numpy as np
from scipy import stats

from common import RAW_CSV, ROOT, SPLITS
from grid_io import read_rows

sys.path.insert(0, str(ROOT))

LABELS = {"true": "Ambientes verdadeiros (teto)", "random": "Aleatória (chão)",
          "erm_errors": "Erros do ERM", "eiil": "EIIL", "fishr_ei": "Fishr-EI (nossa)"}
# Paleta de referência validada (3 primeiras posições passam todos os pares,
# também para daltonismo); teto e chão em cinzento neutro.
STYLE = {
    "true": dict(color="#666666", linestyle="--", marker="s"),
    "random": dict(color="#9c9c9c", linestyle=":", marker="v"),
    "erm_errors": dict(color="#f47230", linestyle="-", marker="o"),
    "eiil": dict(color="#00b894", linestyle="-", marker="D"),
    "fishr_ei": dict(color="#257de0", linestyle="-", marker="o", linewidth=2.6),
}


def mean_ci(values):
    values = np.asarray(values, dtype=float)
    if len(values) < 2:
        return float(values.mean()), 0.0
    half = stats.t.ppf(0.975, len(values) - 1) * values.std(ddof=1) / np.sqrt(len(values))
    return float(values.mean()), float(half)


def collect(rows, metric):
    table = {}
    for row in rows:
        if row.get("dataset") != "cmnist" or row.get(metric) in ("", None):
            continue
        noise = float(row["setting"].split("=")[1])
        table.setdefault(row["method"], {}).setdefault(noise, []).append(float(row[metric]))
    return table


def plot(table, ylabel, title, name, ylim=None):
    import matplotlib.pyplot as plt
    from shared.plotting import save, set_style
    set_style()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for method in SPLITS:
        if method not in table:
            continue
        noises = sorted(table[method])
        stats_ = [mean_ci(table[method][n]) for n in noises]
        means = [m for m, _ in stats_]
        halves = [h for _, h in stats_]
        style = dict(linewidth=2.0, markersize=7)
        style.update(STYLE[method])
        ax.errorbar(noises, means, yerr=halves, capsize=3, label=LABELS[method], **style)
    all_noises = sorted({n for m in table.values() for n in m})
    ax.set_xticks(all_noises)
    ax.set_xticklabels(["%.2f" % n for n in all_noises])
    ax.set_xlabel("Ruído nas etiquetas (label_flipping_prob)")
    ax.set_ylabel(ylabel)
    ax.set_title(title, loc="left")
    if ylim:
        ax.set_ylim(*ylim)
    ax.set_xlim(min(all_noises) - 0.02, max(all_noises) + 0.02)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=9)
    fig.tight_layout()
    save(fig, name)
    plt.close(fig)


def write_table(rows):
    test = collect(rows, "test_acc")
    train = collect(rows, "train_acc")
    purity = collect(rows, "partition_purity")
    noises = sorted({n for m in test.values() for n in m})
    lines = ["| ruído | divisão | n | treino | teste | pureza | G |", "|---|---|---|---|---|---|---|"]
    for noise in noises:
        true_m = np.mean(test.get("true", {}).get(noise, [np.nan]))
        rand_m = np.mean(test.get("random", {}).get(noise, [np.nan]))
        for method in SPLITS:
            if noise not in test.get(method, {}):
                continue
            t, th = mean_ci(test[method][noise])
            tr, trh = mean_ci(train[method][noise])
            p, ph = mean_ci(purity[method][noise])
            gap = (t - rand_m) / (true_m - rand_m) if true_m != rand_m else np.nan
            lines.append("| %.2f | %s | %d | %.3f ± %.3f | %.3f ± %.3f | %.3f ± %.3f | %.2f |" % (
                noise, method, len(test[method][noise]), tr, trh, t, th, p, ph, gap))
    out = ROOT / "results" / "figures" / "cmnist_table.md"
    out.write_text("Colored MNIST, Fishr sobre cada divisão (média ± meia-largura do IC a 95%).\n"
                   "Pureza contra os grupos cor concorda / discorda da etiqueta. "
                   "G = (teste − aleatória) / (verdadeira − aleatória), sobre as médias.\n\n"
                   + "\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main():
    rows = read_rows(RAW_CSV)
    if not rows:
        raise SystemExit("%s vazio; correr run_grid.py primeiro" % RAW_CSV)
    plot(collect(rows, "test_acc"), "Exatidão de teste",
         "Colored MNIST: Fishr treinado sobre cada divisão", "cmnist_test_acc_vs_noise",
         ylim=(0, 1))
    plot(collect(rows, "partition_purity"), "Pureza da partição",
         "Colored MNIST: pureza de cada divisão (grupos cor concorda / discorda)",
         "cmnist_purity_vs_noise", ylim=(0.4, 1.0))
    write_table(rows)


if __name__ == "__main__":
    main()
