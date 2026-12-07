"""Figura do mecanismo de um trabalho (a análise da apresentação, para qualquer dataset).

  a) resíduo ao quadrado ||p - y||^2 do ERM de referência: etiquetas trocadas vs limpas
     (sem ruído: minoritários vs maioritários);
  b) heatmap de h = gradiente centrado ao quadrado, linhas por grupo do Fishr-EI x bloco;
  c) penalização Fishr de um preditor fixo (ERM com etiquetas limpas) com os logits escalados
     por t, em cada divisão: se só desce para t -> 0, a divisão empurra o Fishr para o colapso.

    python noise_study/mechanism.py results/noise_study/waterbirds_noise0.10/mechanism.npz
"""
import sys
from pathlib import Path

import numpy as np

COLORS = {"true": "#222222", "random": "#A9A9A9", "erm_errors": "#8C8C8C", "eiil": "#5A5A5A", "fishr_ei": "#BE5634"}
LABELS = {"true": "true envs", "random": "random", "erm_errors": "ERM errors", "eiil": "EIIL", "fishr_ei": "Fishr-EI"}


def draw(npz_path, png_path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    z = np.load(npz_path, allow_pickle=False)
    names = [str(s) for s in z["attr_names"]]
    attr, r2 = z["attr"].astype(bool), z["resid2"]
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), gridspec_kw=dict(width_ratios=[1, 1.15, 1.15]))
    ds, nz = str(z["dataset"]), float(z["noise"])
    fig.suptitle(f"{ds}, label noise {nz:.2f}: what the Fishr-EI criterion picks up", x=0.01, ha="left", fontsize=13)

    ax = axes[0]
    bins = np.linspace(0, max(float(np.percentile(r2, 99.9)), 1e-6), 30)
    ax.hist(r2[~attr], bins=bins, density=True, color="#A9A9A9", label=names[0])
    if attr.any():
        ax.hist(r2[attr], bins=bins, density=True, color="#BE5634", alpha=0.75, label=names[1])
    ax.set_yscale("log"); ax.set_xlabel("squared residual ||p − y||² (reference ERM)"); ax.set_ylabel("density")
    ax.set_title(f"a  residuals by {names[1]} / {names[0]}", loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=9)

    ax = axes[1]
    H = np.log10(z["H"] + 1e-8)
    vmax = np.percentile(H, 99) if H.size else 0
    im = ax.imshow(H, aspect="auto", cmap="magma", vmin=vmax - 4, vmax=vmax, interpolation="nearest")
    y0 = 0
    for blk in z["blocks"]:
        gname, aname, n = str(blk).split("|")
        n = int(n)
        if n:
            ax.axhline(y0 - 0.5, color="white", lw=0.8)
            ax.text(-1, y0 + n / 2, f"{gname}\n{aname} ({n})", ha="right", va="center", fontsize=8,
                    color="#BE5634" if gname.startswith("small") else "#3F3F3F")
        y0 += n
    ax.set_yticks([]); ax.set_xlabel("gradient coordinate (top 40 by mean h)")
    ax.set_title(f"b  log₁₀ h per example (corr(Σh, residual²) = {float(z['h_resid_corr']):.2f})", loc="left", fontsize=11)
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)

    ax = axes[2]
    for name, curve in zip([str(s) for s in z["curve_names"]], z["curves"]):
        ax.plot(z["temps"], np.maximum(curve, 1e-12), color=COLORS.get(name, "k"), lw=2.4 if name == "fishr_ei" else 1.3,
                label=LABELS.get(name, name))
    ax.set_yscale("log"); ax.set_xlabel("confidence scale t (logits × t)"); ax.set_ylabel("Fishr penalty")
    ax.set_title("c  penalty of a fixed clean-label predictor", loc="left", fontsize=11)
    ax.axvline(1.0, color="#A9A9A9", ls=":", lw=1)
    ax.legend(frameon=False, fontsize=9)
    for a in axes:
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(png_path, dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        draw(Path(p), Path(p).with_suffix(".png"))
        print("escrito", Path(p).with_suffix(".png"))
