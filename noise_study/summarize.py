"""Todas as análises do estudo de ruído, sobre os trabalhos acabados.

    python noise_study/summarize.py                       # results/noise_study
    python noise_study/summarize.py --root results/noise_study_smoke

Por dataset (métrica: worst-group de teste no binário; exatidão no domínio deixado de fora no
DomainBed, média dos domínios por seed):
  T1 tabela: média ± IC 95% por (ruído, divisão), gap closed G = (s - random)/(true - random).
  H1 regra de sucesso (a mesma do Checkpoint 2): Fishr-EI vs EIIL e vs erm_errors, Wilcoxon
     emparelhado por seed, Holm dentro do dataset sobre todos os níveis de ruído.
  H2 mecanismo: com ruído, o grupo pequeno do Fishr-EI tem mais etiquetas trocadas do que o grande?
     (Wilcoxon unilateral da diferença por seed; o mesmo para as outras divisões, como controlo.)
  H3 em todos os trabalhos: a vantagem do Fishr-EI sobre a divisão aleatória acompanha o "gap de
     ruído" (trocadas no pequeno - no grande)? E a pureza? (Spearman por seed.)
  H4 o ruído tira a vantagem do Fishr-EI? (vantagem sobre random ao ruído mais baixo vs ao mais
     alto, Wilcoxon emparelhado por seed.)
  S  família secundária: todos os outros pares de divisões, Holm dentro do dataset.
  X  XAI (binário): árvore de profundidade 2 sobre (atributo espúrio, etiqueta) que imita as
     predições de teste do modelo escolhido; raiz e fidelidade.
Tudo isto é EXPLORATÓRIO (posterior ao pré-registo). Cada secção está em try/except.
"""
import argparse
import itertools
import json
import shutil
import traceback
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

ROOT = Path(__file__).resolve().parents[1]
SPLITS = ["true", "random", "erm_errors", "eiil", "fishr_ei"]
ALL = SPLITS + ["erm"]
COLORS = {"true": "#222222", "random": "#A9A9A9", "erm_errors": "#8C8C8C", "eiil": "#5A5A5A",
          "fishr_ei": "#BE5634", "erm": "#D0D0D0"}


def holm(p):
    p = np.asarray(p, float)
    order, adj, run = np.argsort(p), np.empty(len(p)), 0.0
    for k, i in enumerate(order):
        run = max(run, (len(p) - k) * p[i])
        adj[i] = min(1.0, run)
    return adj


def ci(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < 2:
        return (float(x.mean()) if len(x) else np.nan), np.nan
    return float(x.mean()), float(sps.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)))


def wilcoxon(a, b, alternative="two-sided"):
    d = np.asarray(a, float) - np.asarray(b, float)
    d = d[np.isfinite(d)]
    if len(d) < 2 or not np.any(d != 0):
        return 1.0
    return float(sps.wilcoxon(d, alternative=alternative).pvalue)


def load(root):
    fin, diag, info = [], [], {}
    for d in sorted(root.glob("*_noise*")):
        if not (d / "final.csv").exists():
            continue
        f = pd.read_csv(d / "final.csv")
        f["job"] = d.name
        fin.append(f)
        if (d / "diagnostics.csv").exists():
            dg = pd.read_csv(d / "diagnostics.csv")
            dg["job"] = d.name
            diag.append(dg)
        info[d.name] = d
    if not fin:
        return None, None, info
    F = pd.concat(fin, ignore_index=True)
    if "partition_purity" not in F:
        F["partition_purity"] = np.nan
    # DomainBed: média dos domínios de teste por (seed, divisão) -> uma observação por seed
    F = (F.groupby(["dataset", "noise", "method", "seed"], as_index=False)
          .agg(metric=("metric", "mean"), val_metric=("val_metric", "mean"),
               partition_purity=("partition_purity", "mean"), job=("job", "first")))
    G = pd.concat(diag, ignore_index=True) if diag else pd.DataFrame()
    if len(G):
        G["infer"] = G["infer"].fillna("") if "infer" in G else ""
        num = [c for c in G.columns if c not in ("dataset", "method", "infer", "job", "test_domain", "noise", "seed")
               and pd.api.types.is_numeric_dtype(G[c])]
        G = G.groupby(["dataset", "noise", "method", "infer", "seed"], as_index=False)[num].mean()
    return F, G, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(ROOT / "results" / "noise_study"))
    args = ap.parse_args()
    root = Path(args.root)
    F, G, info = load(root)
    if F is None:
        print("Ainda não há trabalhos acabados em", root)
        return
    md = ["# Estudo de ruído de etiqueta: resultados e testes (exploratório)", "",
          "Métrica: worst-group de teste (binário) ou exatidão no domínio deixado de fora (DomainBed, média dos "
          "domínios por seed). Valores em %. Wilcoxon emparelhado por seed; Holm dentro de cada dataset.", ""]
    out = {}

    def section(name, fn):
        try:
            fn()
        except Exception:
            md.extend([f"**{name}: falhou**", "", "```", traceback.format_exc()[-1500:], "```", ""])

    def t1():
        rows = []
        for (ds, nz, me), g in F.groupby(["dataset", "noise", "method"]):
            m, h = ci(g["metric"])
            rows.append(dict(dataset=ds, noise=nz, method=me, mean=100 * m, ci=100 * h, n=int(g["metric"].notna().sum())))
        T = pd.DataFrame(rows)
        T["gap_closed"] = np.nan
        for (ds, nz), g in T.groupby(["dataset", "noise"]):
            mm = dict(zip(g.method, g["mean"]))
            if "true" in mm and "random" in mm and abs(mm["true"] - mm["random"]) > 1e-9:
                for i in g.index:
                    T.loc[i, "gap_closed"] = (T.loc[i, "mean"] - mm["random"]) / (mm["true"] - mm["random"])
        T.to_csv(root / "T1_table.csv", index=False)
        out["T1"] = T
        md.extend(["## T1. Resultados por dataset e nível de ruído (média ± IC 95%; G = gap closed)", ""])
        for ds, td in T.groupby("dataset"):
            noises = sorted(td.noise.unique())
            md.extend([f"### {ds}", "", "| divisão | " + " | ".join(f"η = {n:.2f}" for n in noises) + " |",
                       "|---|" + "---|" * len(noises)])
            for me in [m for m in ALL if m in set(td.method)]:
                cells = []
                for n in noises:
                    r = td[(td.method == me) & (td.noise == n)]
                    if not len(r):
                        cells.append("")
                        continue
                    s = f"{r['mean'].iloc[0]:.1f} ± {r['ci'].iloc[0]:.1f}"
                    gc = r["gap_closed"].iloc[0]
                    if me in ("erm_errors", "eiil", "fishr_ei") and np.isfinite(gc):
                        s += f" (G {gc:.2f})"
                    cells.append(s)
                md.append(f"| {me} | " + " | ".join(cells) + " |")
            md.append("")

    def h1():
        rows = []
        for ds, gd in F.groupby("dataset"):
            part = []
            for nz, g in gd.groupby("noise"):
                piv = g.pivot_table(index="seed", columns="method", values="metric")
                for opp in ("eiil", "erm_errors"):
                    if "fishr_ei" in piv and opp in piv:
                        pr = piv[["fishr_ei", opp]].dropna()
                        diff = pr["fishr_ei"] - pr[opp]
                        part.append(dict(dataset=ds, noise=nz, comparison=f"fishr_ei vs {opp}", n=len(pr),
                                         mean_diff=100 * diff.mean(), wins=int((diff > 0).sum()),
                                         p=wilcoxon(pr["fishr_ei"], pr[opp])))
            for t, a in zip(part, holm([t["p"] for t in part]) if part else []):
                t["p_holm"] = a
            rows += part
        H = pd.DataFrame(rows)
        H.to_csv(root / "H1_rule.csv", index=False)
        md.extend(["## H1. Regra do Checkpoint 2: Fishr-EI bate EIIL e erm_errors (Holm p < 0.05)?", "",
                   "| dataset | ruído | comparação | diferença | vitórias | p Holm | cumpre? |", "|---|---|---|---|---|---|---|"])
        for r in H.itertuples():
            md.append(f"| {r.dataset} | {r.noise:.2f} | {r.comparison} | {r.mean_diff:+.1f} | {r.wins}/{r.n} | {r.p_holm:.3g} | "
                      f"{'sim' if (r.p_holm < 0.05 and r.mean_diff > 0) else 'não'} |")
        if len(H):
            v = H.assign(ok=(H.p_holm < 0.05) & (H.mean_diff > 0)).groupby(["dataset", "noise"]).ok.all()
            md.extend(["", "Veredito: " + "; ".join(f"{ds} η = {nz:.2f}: {'CUMPRE' if ok else 'não cumpre'}"
                                                   for (ds, nz), ok in v.items())])
        md.append("")

    def h2():
        if not len(G) or "flip_rate_small" not in G:
            return
        rows = []
        for (ds, nz, me), g in G[(G.noise > 0) & G.method.isin(SPLITS)].groupby(["dataset", "noise", "method"]):
            g = g.groupby("seed")[["flip_rate_small", "flip_rate_large", "share_of_flipped_in_small", "frac_small"]].mean()
            gap = (g.flip_rate_small - g.flip_rate_large).dropna()
            if not len(gap):
                continue
            rows.append(dict(dataset=ds, noise=nz, method=me, frac_small=g.frac_small.mean(),
                             flip_small=g.flip_rate_small.mean(), flip_large=g.flip_rate_large.mean(),
                             share_in_small=g.share_of_flipped_in_small.mean(), gap=gap.mean(),
                             p_gap_gt_0=wilcoxon(gap, np.zeros(len(gap)), "greater")))
        H = pd.DataFrame(rows)
        H.to_csv(root / "H2_mechanism.csv", index=False)
        if not len(H):
            return
        md.extend(["## H2. Mecanismo: o grupo pequeno concentra as etiquetas trocadas?", "",
                   "| dataset | ruído | divisão | grupo pequeno | trocadas peq. | trocadas gr. | % das trocadas no peq. | p (gap > 0) |",
                   "|---|---|---|---|---|---|---|---|"])
        for r in H.itertuples():
            md.append(f"| {r.dataset} | {r.noise:.2f} | {r.method} | {r.frac_small:.3f} | {r.flip_small:.3f} | "
                      f"{r.flip_large:.3f} | {100 * r.share_in_small:.0f}% | {r.p_gap_gt_0:.3g} |")
        md.append("")

    def h3():
        if not len(G) or "flip_rate_small" not in G:
            return
        piv = F.pivot_table(index=["dataset", "noise", "seed"], columns="method", values="metric")
        if "fishr_ei" not in piv or "random" not in piv:
            return
        adv = (piv["fishr_ei"] - piv["random"]).rename("adv")
        cols = [c for c in ("flip_rate_small", "flip_rate_large", "purity") if c in G]
        dg = G[G.method == "fishr_ei"].groupby(["dataset", "noise", "seed"])[cols].mean()
        dg["noise_gap"] = dg.flip_rate_small - dg.flip_rate_large
        J = dg.join(adv, how="inner").reset_index()
        J.to_csv(root / "H3_points.csv", index=False)
        lines = ["## H3. A vantagem do Fishr-EI sobre random acompanha o gap de ruído? (Spearman, uma obs. por seed)", ""]
        for col, lab in (("noise_gap", "gap de ruído (trocadas peq. − gr.)"), ("purity", "pureza contra o atalho")):
            if col in J and J[col].notna().sum() > 3:
                ok = J[[col, "adv"]].dropna()
                rho, p = sps.spearmanr(ok[col], ok["adv"])
                lines.append(f"- {lab}: ρ = {rho:.2f}, p = {p:.3g} (n = {len(ok)})")
        md.extend(lines + [""])
        out["H3"] = J

    def h4():
        rows = []
        for ds, gd in F.groupby("dataset"):
            piv = gd.pivot_table(index=["noise", "seed"], columns="method", values="metric")
            if "fishr_ei" not in piv or "random" not in piv:
                continue
            adv = (piv["fishr_ei"] - piv["random"]).unstack(0)
            noises = sorted(adv.columns)
            if len(noises) < 2:
                continue
            lo, hi = noises[0], noises[-1]
            pr = adv[[lo, hi]].dropna()
            rows.append(dict(dataset=ds, noise_low=lo, noise_high=hi, adv_low=100 * pr[lo].mean(),
                             adv_high=100 * pr[hi].mean(), n=len(pr), p=wilcoxon(pr[lo], pr[hi])))
        H = pd.DataFrame(rows)
        H.to_csv(root / "H4_noise_effect.csv", index=False)
        if len(H):
            md.extend(["## H4. O ruído tira a vantagem do Fishr-EI sobre random?", "",
                       "| dataset | vantagem a η baixo | vantagem a η alto | n | p |", "|---|---|---|---|---|"])
            for r in H.itertuples():
                md.append(f"| {r.dataset} | {r.adv_low:+.1f} (η = {r.noise_low:.2f}) | {r.adv_high:+.1f} (η = {r.noise_high:.2f}) | {r.n} | {r.p:.3g} |")
            md.append("")

    def sec():
        rows = []
        for ds, gd in F.groupby("dataset"):
            part = []
            for nz, g in gd.groupby("noise"):
                piv = g.pivot_table(index="seed", columns="method", values="metric")
                for a, b in itertools.combinations([m for m in SPLITS if m in piv], 2):
                    if {a, b} in ({"fishr_ei", "eiil"}, {"fishr_ei", "erm_errors"}):
                        continue
                    pr = piv[[a, b]].dropna()
                    part.append(dict(dataset=ds, noise=nz, a=a, b=b, mean_diff=100 * (pr[a] - pr[b]).mean(),
                                     n=len(pr), p=wilcoxon(pr[a], pr[b])))
            for t, h in zip(part, holm([t["p"] for t in part]) if part else []):
                t["p_holm"] = h
            rows += part
        S = pd.DataFrame(rows)
        S.to_csv(root / "S_secondary.csv", index=False)
        md.extend(["## S. Família secundária (tabela completa em S_secondary.csv)", ""])
        if len(S):
            sig = S[S.p_holm < 0.05]
            md.append(f"{len(sig)} de {len(S)} comparações com Holm p < 0.05.")
            for r in sig.itertuples():
                md.append(f"- {r.dataset} η = {r.noise:.2f}: {r.a} − {r.b} = {r.mean_diff:+.1f} (p Holm {r.p_holm:.3g})")
        md.append("")

    def xai():
        from sklearn.tree import DecisionTreeClassifier
        rows = []
        for job, d in info.items():
            sp = d / "selected_hparams.json"
            if not sp.exists():
                continue
            sel = json.loads(sp.read_text()).get("None")
            if not sel:
                continue
            for pf in sorted(d.glob("preds_*.npz")):
                z = np.load(pf)
                if "ate" not in z.files:
                    continue
                Xs = np.stack([z["ate"], z["yte"]], 1)
                settings = [str(s) for s in z["settings"]]
                for method, c in sel.items():
                    if method == "erm":
                        continue
                    key = method if not c["infer"] else f"{method}__{c['infer']}".replace("=", "-").replace(",", "_")
                    if key not in z.files or c["setting"] not in settings:
                        continue
                    p = z[key][settings.index(c["setting"])]
                    tree = DecisionTreeClassifier(max_depth=2, random_state=0).fit(Xs, p)
                    f0 = tree.tree_.feature[0]
                    rows.append(dict(job=job, method=method, file=pf.stem,
                                     root=["spurious attribute", "label"][f0] if f0 >= 0 else "none",
                                     fidelity=float((tree.predict(Xs) == p).mean())))
        X = pd.DataFrame(rows)
        if not len(X):
            return
        X.to_csv(root / "X_xai.csv", index=False)
        md.extend(["## X. XAI: árvore de profundidade 2 sobre (atributo espúrio, etiqueta)", "",
                   "| trabalho | divisão | raiz = atributo espúrio | raiz = etiqueta | fidelidade |", "|---|---|---|---|---|"])
        for (job, me), g in X.groupby(["job", "method"]):
            md.append(f"| {job} | {me} | {(g.root == 'spurious attribute').sum()}/{len(g)} | "
                      f"{(g.root == 'label').sum()}/{len(g)} | {g.fidelity.mean():.2f} |")
        md.append("")

    def figs():
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        T = out.get("T1")
        if T is not None and len(T):
            dsl = sorted(T.dataset.unique())
            fig, axes = plt.subplots(1, len(dsl), figsize=(4.6 * len(dsl), 3.8), squeeze=False)
            for ax, ds in zip(axes[0], dsl):
                for me in ALL:
                    t = T[(T.dataset == ds) & (T.method == me)].sort_values("noise")
                    if len(t):
                        ax.errorbar(t.noise, t["mean"], yerr=t["ci"], color=COLORS[me], marker="o", ms=4, capsize=2,
                                    lw=2.4 if me == "fishr_ei" else 1.2, label=me)
                ax.set_title(ds, loc="left"); ax.set_xlabel("injected label noise η")
                ax.set_ylabel("worst-group / held-out-domain acc. (%)")
                for s in ("top", "right"):
                    ax.spines[s].set_visible(False)
            axes[0][-1].legend(frameon=False, fontsize=8)
            fig.tight_layout(); fig.savefig(root / "fig_metric_vs_noise.png", dpi=170); plt.close(fig)
            md.extend(["![métrica vs ruído](fig_metric_vs_noise.png)", ""])
        J = out.get("H3")
        if J is not None and len(J):
            fig, ax = plt.subplots(figsize=(5.5, 4))
            for ds, g in J.groupby("dataset"):
                ax.scatter(g.noise_gap, 100 * g.adv, s=18, label=ds, alpha=0.8)
            ax.axhline(0, color="#A9A9A9", lw=1); ax.axvline(0, color="#A9A9A9", lw=1)
            ax.set_xlabel("noise gap of the Fishr-EI split (flipped in small − in large)")
            ax.set_ylabel("Fishr-EI − random (points)")
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
            ax.legend(frameon=False, fontsize=8)
            fig.tight_layout(); fig.savefig(root / "fig_noise_gap_vs_advantage.png", dpi=170); plt.close(fig)
            md.extend(["![gap de ruído vs vantagem](fig_noise_gap_vs_advantage.png)", ""])
        mech = sorted(root.glob("*_noise*/mechanism.png"))
        if mech:
            (root / "mechanism").mkdir(exist_ok=True)
            md.extend(["## Figuras do mecanismo (uma por trabalho)", ""])
            for p in mech:
                shutil.copy(p, root / "mechanism" / f"{p.parent.name}.png")
                md.append(f"![{p.parent.name}](mechanism/{p.parent.name}.png)")
            md.append("")

    for name, fn in (("T1", t1), ("H1", h1), ("H2", h2), ("H3", h3), ("H4", h4), ("S", sec), ("X", xai), ("figuras", figs)):
        section(name, fn)
    md.extend(["## Trabalhos incluídos", ""] + [f"- {j}" for j in info] + [""])
    (root / "summary.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print("\nescrito:", root / "summary.md")


if __name__ == "__main__":
    main()
