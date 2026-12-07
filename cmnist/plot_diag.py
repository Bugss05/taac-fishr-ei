"""Figura: exatidão de teste vs gap da forma entre grupos (results/cmnist/diag_sweep.csv)."""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
rows = list(csv.DictReader(open(ROOT / "results/cmnist/diag_sweep.csv", encoding="utf-8")))
STYLE = {  # cores e nomes das regras visuais do guião
    "true": ("#222222", "true"), "ideal_cor": ("#A9A9A9", "ideal (colour)"),
    "eiil": ("#6B6B6B", "EIIL"), "fishr_ei": ("#BE5634", "Fishr-EI"),
}
OFFSET = {("0.05", "true"): (10, 2), ("0.05", "ideal_cor"): (10, -14),
          ("0.25", "true"): (10, 2), ("0.25", "ideal_cor"): (10, -16), ("0.25", "eiil"): (10, 2)}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": "#3F3F3F",
                     "axes.labelcolor": "#3F3F3F", "xtick.color": "#3F3F3F", "ytick.color": "#3F3F3F"})
fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
for ax, noise in zip(axes, ("0.05", "0.25")):
    sub = [r for r in rows if r["noise"] == noise]
    erm = sum(float(r["erm_ref_test_acc"]) for r in sub) / len(sub)
    ax.axhline(100 * erm, ls="--", lw=1, color="#A9A9A9")
    ax.text(0.68, 100 * erm + 1, "ERM reference", color="#6B6B6B", fontsize=9, ha="right")
    by = defaultdict(list)
    for r in sub:
        by[r["split"]].append((float(r["shape_gap"]), 100 * float(r["test_acc"])))
    for split in ("true", "ideal_cor", "eiil", "fishr_ei"):
        color, label = STYLE[split]
        pts = by[split]
        ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=28, color=color, alpha=0.75,
                   edgecolors="none", zorder=3)
        mx = sum(p[0] for p in pts) / len(pts); my = sum(p[1] for p in pts) / len(pts)
        ax.scatter([mx], [my], s=120, color=color, edgecolors="white", linewidths=1.5, zorder=4)
        ax.annotate("%s %.1f" % (label, my), (mx, my), xytext=OFFSET.get((noise, split), (8, -4)),
                    textcoords="offset points", color=color, fontsize=10, weight="bold")
    ax.set_title("Colored MNIST, label noise %s" % noise, loc="left", color="#222222", fontsize=12)
    ax.set_xlabel("Shape-accuracy gap between the two inferred groups")
    ax.set_xlim(-0.03, 0.72)
    ax.grid(color="#E3E3E3", lw=0.8); ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
axes[0].set_ylabel("OOD test accuracy (%)")
fig.text(0.01, 0.01, "Fishr (paper hyperparameters) trained on each split. Small dots: 10 seeds; "
         "large dots: mean. Source: results/cmnist/diag_sweep.csv", color="#A9A9A9", fontsize=8.5)
fig.tight_layout(rect=(0, 0.04, 1, 1))
out = ROOT / "results/figures/cmnist_acc_vs_shape_gap.png"
fig.savefig(out, dpi=200); fig.savefig(out.with_suffix(".pdf"))
print(out)
