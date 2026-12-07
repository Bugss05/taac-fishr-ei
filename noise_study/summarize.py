"""Resume o estudo de ruído: tabela, testes e figura a partir de results/noise_study/*/final.csv.

    python noise_study/summarize.py

Escreve results/noise_study/summary.md, summary_table.csv, tests.csv, mechanism.csv e
results/noise_study/wga_vs_noise.png.
Testes: Fishr-EI vs EIIL e vs erm_errors (Wilcoxon emparelhado por seed, bilateral), Holm dentro de
cada dataset sobre todos os níveis de ruído corridos. É uma análise EXPLORATÓRIA, posterior ao
pré-registo do Checkpoint 2: não entra na regra de sucesso.
Se não houver corrida própria do Waterbirds a ruído 0, usa a grelha principal
(results/raw/waterbirds.csv) como ponto de partida da curva, marcada como tal.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "noise_study"
METHODS = ["true", "random", "erm_errors", "eiil", "fishr_ei", "erm"]
COLORS = {"true": "#222222", "random": "#A9A9A9", "erm_errors": "#6B6B6B", "eiil": "#3F3F3F",
          "fishr_ei": "#BE5634", "erm": "#C8C8C8"}


def holm(p):
    p = np.asarray(p, float); m = len(p); order = np.argsort(p)
    adj = np.empty(m); run = 0.0
    for k, i in enumerate(order):
        run = max(run, (m - k) * p[i]); adj[i] = min(1.0, run)
    return adj


def ci(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 2:
        return (x.mean() if len(x) else np.nan), np.nan
    return x.mean(), sps.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def load():
    frames, diags = [], []
    for d in sorted(OUT.glob("*_noise*")):
        if d.name.endswith("_quick") or not (d / "final.csv").exists():
            continue
        f = pd.read_csv(d / "final.csv"); f["source"] = d.name; frames.append(f)
        if (d / "diagnostics.csv").exists():
            diags.append(pd.read_csv(d / "diagnostics.csv"))
    if not frames:
        sys.exit("Nada em results/noise_study/*/final.csv ainda.")
    df = pd.concat(frames, ignore_index=True)
    main = ROOT / "results" / "raw" / "waterbirds.csv"
    if not ((df.dataset == "waterbirds") & (df.noise == 0)).any() and main.exists():
        m = pd.read_csv(main); m["noise"] = 0.0; m["source"] = "main grid (results/raw/waterbirds.csv)"
        df = pd.concat([df, m[[c for c in m.columns if c in df.columns or c == "source"]]], ignore_index=True)
    return df, (pd.concat(diags, ignore_index=True) if diags else pd.DataFrame())


def main():
    df, diag = load()
    rows = []
    for (ds, nz, me), g in df.groupby(["dataset", "noise", "method"]):
        m, h = ci(g["worst_group_acc"]); ma, _ = ci(g["test_acc"])
        rows.append(dict(dataset=ds, noise=nz, method=me, wga=100 * m, wga_ci=100 * h, avg_acc=100 * ma,
                         n=int(g["worst_group_acc"].notna().sum()), source=g["source"].iloc[0]))
    table = pd.DataFrame(rows)
    table.to_csv(OUT / "summary_table.csv", index=False)

    tests = []
    own = df[~df["source"].str.startswith("main grid")]          # testes só sobre corridas deste estudo
    for ds, gd in own.groupby("dataset"):
        part = []
        for nz, g in gd.groupby("noise"):
            piv = g.pivot_table(index="seed", columns="method", values="worst_group_acc")
            for opp in ("eiil", "erm_errors"):
                if "fishr_ei" not in piv or opp not in piv:
                    continue
                pr = piv[["fishr_ei", opp]].dropna()
                if len(pr) < 2:
                    continue
                diff = pr["fishr_ei"] - pr[opp]
                p = sps.wilcoxon(pr["fishr_ei"], pr[opp]).pvalue if (diff != 0).any() else 1.0
                part.append(dict(dataset=ds, noise=nz, comparison=f"fishr_ei vs {opp}", n=len(pr),
                                 mean_diff=100 * diff.mean(), wins=int((diff > 0).sum()), p=p))
        if part:
            adj = holm([t["p"] for t in part])
            for t, a in zip(part, adj):
                t["p_holm"] = a
            tests += part
    tests = pd.DataFrame(tests)
    tests.to_csv(OUT / "tests.csv", index=False)

    mech = pd.DataFrame()
    if len(diag):
        cols = [c for c in ("frac_small", "purity", "flip_rate_small", "flip_rate_large",
                            "share_of_flipped_in_small", "agree_with_erm_errors") if c in diag]
        mech = diag.groupby(["dataset", "noise", "method"])[cols].mean().reset_index()
        mech.to_csv(OUT / "mechanism.csv", index=False)

    # figura
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    dsets = sorted(table.dataset.unique())
    fig, axes = plt.subplots(1, len(dsets), figsize=(5.2 * len(dsets), 3.8), squeeze=False)
    for ax, ds in zip(axes[0], dsets):
        t = table[table.dataset == ds]
        for me in METHODS:
            tm = t[t.method == me].sort_values("noise")
            if not len(tm):
                continue
            ax.errorbar(tm.noise, tm.wga, yerr=tm.wga_ci, color=COLORS[me], marker="o", ms=4,
                        lw=2.2 if me == "fishr_ei" else 1.2, capsize=2, label=me)
        ax.set_title(ds, loc="left"); ax.set_xlabel("injected label noise (training)")
        ax.set_ylabel("worst-group test accuracy (%)")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0][-1].legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(OUT / "wga_vs_noise.png", dpi=200); plt.close(fig)

    # relatório
    lines = ["# Estudo de ruído de etiqueta (exploratório)", "",
             "Worst-group de teste (%), média das seeds ± meia-largura do IC 95%.", ""]
    for ds in dsets:
        t = table[table.dataset == ds]
        piv = t.pivot_table(index="method", columns="noise", values="wga").reindex(
            [m for m in METHODS if m in set(t.method)])
        pci = t.pivot_table(index="method", columns="noise", values="wga_ci").reindex(piv.index)
        lines += [f"## {ds}", "", "| método | " + " | ".join(f"η = {c:.2f}" for c in piv.columns) + " |",
                  "|---|" + "---|" * len(piv.columns)]
        for me in piv.index:
            lines.append(f"| {me} | " + " | ".join(
                f"{piv.loc[me, c]:.1f} ± {pci.loc[me, c]:.1f}" if np.isfinite(piv.loc[me, c]) else "" for c in piv.columns) + " |")
        if len(tests):
            tt = tests[tests.dataset == ds]
            lines += ["", "| ruído | comparação | diferença | vitórias | p Holm |", "|---|---|---|---|---|"]
            for r in tt.itertuples():
                lines.append(f"| {r.noise:.2f} | {r.comparison} | {r.mean_diff:+.1f} | {r.wins}/{r.n} | {r.p_holm:.3g} |")
        if len(mech):
            mm = mech[(mech.dataset == ds) & mech.method.isin(["fishr_ei", "erm_errors", "eiil"])]
            if "flip_rate_small" in mm:
                lines += ["", "Mecanismo (média das seeds): taxa de etiquetas trocadas no grupo pequeno vs no grande.", "",
                          "| ruído | divisão | grupo pequeno | trocadas no pequeno | trocadas no grande | % das trocadas no pequeno |",
                          "|---|---|---|---|---|---|"]
                for r in mm.itertuples():
                    lines.append(f"| {r.noise:.2f} | {r.method} | {r.frac_small:.3f} | {r.flip_rate_small:.3f} | "
                                 f"{r.flip_rate_large:.3f} | {100 * r.share_of_flipped_in_small:.0f}% |"
                                 if r.noise > 0 and np.isfinite(r.flip_rate_small) else f"| {r.noise:.2f} | {r.method} | {r.frac_small:.3f} | | | |")
        srcs = sorted(set(t.source))
        lines += ["", "Fontes: " + "; ".join(srcs), ""]
    lines += ["![WGA vs ruído](wga_vs_noise.png)", ""]
    (OUT / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
