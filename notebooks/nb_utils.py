"""Helpers for the final notebook: load the saved results, build the tables and draw the figures.

Everything here only reads files under results/. The experiments themselves live in cmnist/,
waterbirds/ and noise_study/ and are started by run_all.py.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import Image, display

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from shared import report, stats                      # noqa: E402
from shared.results_io import read_all                 # noqa: E402

RES = ROOT / "results"
NS = RES / "noise_study"
SAMPLES = RES / "samples"
MECH = RES / "mechanism"

ORDER = ["erm", "erm_control", "random", "erm_errors", "eiil", "fishr_ei", "true"]
NAME = {"erm": "ERM", "erm_control": "ERM stopped at step 300", "random": "random split", "erm_errors": "ERM-error split",
        "eiil": "EIIL", "fishr_ei": "Fishr-EI (ours)", "true": "true environments"}
DATASET = {"waterbirds": "Waterbirds", "celebA": "CelebA", "civilcomments": "CivilComments", "PACS": "PACS", "cmnist": "Colored MNIST"}
XAI_ROOT = {"cor": "colour", "digito<5": "digit < 5", "nenhuma": "no split (constant model)", "passaro": "bird type",
            "fundo": "background", "spurious attribute": "spurious attribute", "label": "label"}
COL = {"true": "#222222", "random": "#A9A9A9", "erm_errors": "#8C8C8C", "eiil": "#5A5A5A", "fishr_ei": "#BE5634", "erm": "#C9C9C9"}
RUST, DARK, MID, LIGHT = "#BE5634", "#222222", "#6B6B6B", "#A9A9A9"
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False, "font.size": 10})


# ----------------------------------------------------------------------------- display
def show(df, caption=None, digits=1, formats=None, highlight=None):
    """A results table, formatted: no index, fixed decimals, optional row highlight (Fishr-EI)."""
    fmt = {c: f"{{:.{digits}f}}" for c in df.columns if pd.api.types.is_float_dtype(df[c])}
    fmt.update(formats or {})
    st = df.style.format(fmt, na_rep="").hide(axis="index")
    if caption:
        st = st.set_caption(caption)
    if highlight is not None:
        col, val = highlight
        st = st.apply(lambda r: ["color: #BE5634; font-weight: bold" if r[col] == val else "" for _ in r], axis=1)
    return st.set_table_styles([{"selector": "caption", "props": "caption-side: top; font-weight: bold; text-align: left"},
                                {"selector": "th", "props": "text-align: left"},
                                {"selector": "td", "props": "text-align: left; vertical-align: top"}])


def sample(name, width=900):
    display(Image(filename=str(SAMPLES / name), width=width))


def text_samples(name):
    """A small text table rendered as Markdown, so it reads well in Jupyter and on GitHub."""
    from IPython.display import Markdown
    df = pd.read_csv(SAMPLES / name)
    cell = lambda v: str(v).replace("|", "/")
    lines = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in df.itertuples(index=False)]
    display(Markdown("\n".join(lines)))


# ----------------------------------------------------------------------------- background and reproduction
def paper_vs_ours():
    lines = [l for l in (RES / "cmnist" / "fishr_reproduction.md").read_text(encoding="utf-8").splitlines() if l.startswith("| ")]
    rows = [[c.strip() for c in l.strip("|").split("|")] for l in lines[1:] if not l.startswith("|---")]
    rows = [r for r in rows if not set(r[0]) <= set("-")]
    return show(pd.DataFrame(rows, columns=["method", "train, paper", "test, paper", "train, ours", "test, ours"]),
                "Colored MNIST, label noise 0.25: Fishr paper (Table 2) vs our run of the official code (mean ± std, %)",
                highlight=("method", "Fishr"))


# ----------------------------------------------------------------------------- main results
def load_main():
    df = read_all()
    df["setting"] = df["setting"].astype(str)
    return df, report.run_stats(df)


def results_table(df, res, dataset):
    """Mean over 10 seeds ± 95% CI, purity, gap closed and Holm p of Fishr-EI against each split."""
    sub = df[df.dataset == dataset]
    summ = stats.summary_table(sub)
    metric = report.METRIC[dataset]
    G = stats.gap_closed_table(sub, metric=metric)
    pur_name = "colour purity" if dataset == "cmnist" else "purity"
    colour = None
    if dataset == "cmnist":   # the common CSV stores purity against the benchmark environments; the text discusses the colour groups
        ss = pd.read_csv(RES / "cmnist" / "split_stats.csv")
        colour = ss.groupby([ss.setting.astype(float), "method"]).purity_color_group.mean()
    rows = []
    for _, r in summ.iterrows():
        m = r["method"]
        g = G[(G.setting == r["setting"]) & (G.method == m)]
        p, fam = report._p_vs_ours(res, dataset, r["setting"], m)
        rows.append({"label noise" if dataset == "cmnist" else "setting": float(r["setting"]) if dataset == "cmnist" else r["setting"], "split": NAME[m],
                     "OOD test acc. (%)" if dataset == "cmnist" else "worst-group acc. (%)":
                         f"{100 * r[metric + '_mean']:.1f} ± {100 * r[metric + '_ci']:.1f}",
                     pur_name: colour[(float(r["setting"]), m)] if colour is not None else r["partition_purity_mean"], "gap closed G": g.G.iloc[0] if len(g) and m not in ("erm", "erm_control") else np.nan,
                     "Holm p (Fishr-EI vs this)": p, "family": {"principal": "primary", "secundária": "secondary"}.get(fam, ""), "_o": ORDER.index(m)})
    if dataset == "cmnist":   # plain ERM: the reference model that every inferred split starts from
        e = pd.read_csv(RES / "cmnist" / "erm_reference.csv")
        for s, g in e.groupby("setting"):
            rows.append({"label noise": s, "split": "ERM (no split)", "OOD test acc. (%)":
                         f"{100 * g.test_acc.mean():.1f} ± {100 * 2.262 * g.test_acc.std() / np.sqrt(len(g)):.1f}", "_o": -1})
    t = pd.DataFrame(rows).sort_values([t for t in ("label noise", "setting") if t in rows[0]] + ["_o"]).drop(columns="_o")
    if dataset == "waterbirds":
        t = t.drop(columns="setting")
    return show(t, f"{DATASET[dataset]}: 10 seeds per split", digits=2, formats={"Holm p (Fishr-EI vs this)": "{:.4f}"},
                highlight=("split", NAME["fishr_ei"]))


def verdict(res):
    prim = res[(res.family == "primary") & (res.a == "fishr_ei")]
    t = pd.DataFrame({"dataset": prim.dataset.map(DATASET), "label noise": prim.setting.replace("default", "none"), "Fishr-EI vs": prim.b.map(NAME),
                      "difference (points)": 100 * prim.mean_diff, "Holm p": prim.p_holm, "Fishr-EI better and significant": prim.a_better.map({True: "yes", False: "no"})})
    return show(t, "Success rule: Fishr-EI must beat EIIL and the ERM-error split (paired Wilcoxon, Holm p < 0.05)",
                formats={"Holm p": "{:.4f}"})


def fig_main(df):
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
    wb = df[df.dataset == "waterbirds"]
    ms = [m for m in ORDER if m in set(wb.method)]
    for i, m in enumerate(ms):
        s = stats.summary_ci(100 * wb.loc[wb.method == m, "worst_group_acc"].to_numpy())
        axes[0].bar(i, s["mean"], yerr=s["half_width"], capsize=3, color=COL.get(m, "#DDDDDD"))
    axes[0].set_xticks(range(len(ms))); axes[0].set_xticklabels([NAME[m].replace(" (ours)", "") for m in ms], rotation=30, ha="right")
    axes[0].set_ylim(40, 80); axes[0].set_ylabel("worst-group accuracy (%)"); axes[0].set_title("Waterbirds", loc="left")
    cm = df[df.dataset == "cmnist"].assign(noise=lambda d: d.setting.astype(float))
    for m in ["true", "random", "erm_errors", "eiil", "fishr_ei"]:
        g = cm[cm.method == m].groupby("noise").test_acc.agg(["mean", "std", "count"])
        axes[1].errorbar(g.index, 100 * g["mean"], yerr=196 * g["std"] / np.sqrt(g["count"]), marker="o", capsize=3,
                         color=COL[m], lw=2.5 if m == "fishr_ei" else 1.2, label=NAME[m])
    axes[1].set_xlabel("label noise"); axes[1].set_ylabel("OOD test accuracy (%)"); axes[1].set_title("Colored MNIST", loc="left")
    axes[1].legend(frameon=False, fontsize=8); plt.tight_layout(); plt.show()


def controls_table(df):
    c = report.lambda0_control(df, pd.read_csv(RES / "controls" / "waterbirds_lambda0.csv"))
    t = pd.DataFrame({"split": c["divisão"].map(NAME), "λ = 0 (%)": 100 * c["λ=0"], "with penalty (%)": 100 * c["com penalização"],
                      "effect (points)": 100 * c["efeito da penalização"], "seeds in favour": c["seeds a favor"], "Holm p": c["p ajustado"]})
    return show(t, "Waterbirds worst group: Fishr with its penalty vs the same training with λ = 0", formats={"Holm p": "{:.4f}"},
                highlight=("split", NAME["fishr_ei"]))


# ----------------------------------------------------------------------------- XAI
def xai_cmnist(df):
    x = pd.read_csv(RES / "xai" / "cmnist_xai.csv")
    tr = df[df.dataset == "cmnist"].assign(setting=lambda d: d.setting.astype(float)).groupby(["setting", "method"]).train_acc.mean()
    rows = []
    for (s, m), g in x.groupby(["setting", "method"]):
        top = g.tree_root.value_counts()
        rows.append({"label noise": s, "split": NAME[m], "predictions that flip with the colour (%)": 100 * g.cf_flip_rate.mean(),
                     "tree root (seeds)": f"{XAI_ROOT[top.index[0]]} ({top.iloc[0]}/{len(g)})", "tree fidelity": g.tree_fidelity.mean(),
                     "train accuracy (%)": 100 * tr.loc[(s, m)], "_o": ORDER.index(m)})
    t = pd.DataFrame(rows).sort_values(["label noise", "_o"]).drop(columns="_o")
    return show(t, "Colored MNIST, post-hoc XAI of the final models (10 seeds per row)", formats={"tree fidelity": "{:.2f}", "label noise": "{:.2f}"},
                highlight=("split", NAME["fishr_ei"]))


def xai_waterbirds():
    s = pd.read_csv(RES / "xai" / "waterbirds_surrogate.csv")
    t = s.groupby("method").agg(fidelity=("fidelity", "mean"), root=("root", lambda r: f"{XAI_ROOT[r.mode()[0]]} ({(r == r.mode()[0]).sum()}/{len(r)})")).reset_index()
    t["_o"] = t.method.map(ORDER.index); t = t.sort_values("_o"); t["method"] = t.method.map(NAME)
    return show(t.drop(columns="_o").rename(columns={"method": "model", "root": "tree root (seeds)", "fidelity": "tree fidelity"}),
                "Waterbirds, surrogate tree on (background, bird type)", digits=2)


def xai_noise(noise=0.0):
    X = pd.read_csv(NS / "X_xai.csv")
    X["dataset"] = X.job.str.split("_noise").str[0]; X["noise"] = X.job.str.split("_noise").str[1].astype(float)
    X = X[X.noise == noise]
    t = X.groupby(["method", "dataset"]).root.apply(lambda r: f"{(r == 'spurious attribute').sum()}/{len(r)}").unstack("dataset")
    t = t[[d for d in ("waterbirds", "celebA", "civilcomments") if d in t]].rename(columns=DATASET)
    t = t.reindex([m for m in ORDER if m in t.index]); t.index = t.index.map(NAME)
    return show(t.reset_index().rename(columns={"method": "split"}),
                f"Seeds where the final model's surrogate tree splits first on the spurious attribute (label noise {noise:g})",
                highlight=("split", NAME["fishr_ei"]))


# ----------------------------------------------------------------------------- failure diagnostic (Colored MNIST)
DIAG_NAME = {"true": "true environments", "ideal_cor": "ideal colour split", "eiil": "EIIL", "fishr_ei": "Fishr-EI (ours)"}


def diag_table():
    d = pd.read_csv(RES / "cmnist" / "diag_sweep.csv")
    a = d.groupby(["noise", "split"]).agg(test=("test_acc", "mean"), collapsed=("collapsed", "sum"), small=("group1_fraction", "mean"),
                                          f1=("label_flip_g1", "mean"), f0=("label_flip_g0", "mean"), gap=("shape_gap", "mean"),
                                          purity=("purity_color", "mean")).reset_index()
    a["_o"] = a.split.map(list(DIAG_NAME).index); a = a.sort_values(["noise", "_o"])
    t = pd.DataFrame({"label noise": a.noise, "split": a.split.map(DIAG_NAME), "OOD test acc. (%)": 100 * a.test,
                      "collapsed seeds": a.collapsed.astype(int).astype(str) + "/10", "small group (%)": 100 * a.small,
                      "flipped labels, small group (%)": 100 * a.f1, "flipped labels, large group (%)": 100 * a.f0,
                      "shape gap": a.gap, "colour purity": a.purity})
    return show(t, "Colored MNIST: inside the inferred groups (10 seeds per row)", formats={"shape gap": "{:.2f}", "colour purity": "{:.2f}", "label noise": "{:.2f}"},
                highlight=("split", DIAG_NAME["fishr_ei"]))


def fig_shape_gap():
    d = pd.read_csv(RES / "cmnist" / "diag_sweep.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), sharey=True)
    mk = {"true": ("o", DARK), "ideal_cor": ("D", MID), "eiil": ("^", "#5A5A5A"), "fishr_ei": ("s", RUST)}
    for ax, nz in zip(axes, (0.05, 0.25)):
        for sp_, (m, c) in mk.items():
            g = d[(d.noise == nz) & (d.split == sp_)]
            ax.scatter(g.shape_gap, 100 * g.test_acc, marker=m, color=c, label=DIAG_NAME[sp_], alpha=0.85)
        ax.set_title(f"label noise {nz}", loc="left"); ax.set_xlabel("shape gap between the two groups")
    axes[0].set_ylabel("OOD test accuracy (%)"); axes[0].legend(frameon=False, fontsize=8); plt.tight_layout(); plt.show()


# ----------------------------------------------------------------------------- the gradient mechanism
def _mech(noise):
    return np.load(MECH / f"cmnist_mechanism_{noise}.npz")


def mechanism_table():
    rows = []
    for nz in (0.05, 0.25):
        S = _mech(nz); fit = S["fit"]; q = S["q"][fit]; fl = S["flip"][fit]; er = S["err"][fit]; r2 = S["r"][fit].astype(float) ** 2
        rows.append({"label noise": nz, "small group (%)": 100 * q.mean(), "ERM errors in the small group (%)": 100 * q[er].mean(),
                     "agreement with the ERM-error split (%)": 100 * max((q == er).mean(), (q != er).mean()),
                     "mean squared error, flipped": r2[fl].mean(), "mean squared error, clean": r2[~fl].mean(),
                     "correlation of h with the squared error": np.corrcoef(S["hsum"][fit], r2)[0, 1]})
    return show(pd.DataFrame(rows), "Colored MNIST, reference ERM of seed 0: what Fishr-EI's criterion sees", digits=2,
                formats={"small group (%)": "{:.1f}", "ERM errors in the small group (%)": "{:.0f}", "agreement with the ERM-error split (%)": "{:.0f}"})


def penalty_curves(S, cs=np.linspace(0.5, 0.95, 46)):
    """Fishr penalty of a shape-only predictor with confidence c, measured on each split and in closed form."""
    fit = S["fit"]; y = S["y"][fit].astype(float); dg = S["digit_lt5"][fit].astype(float); fl = S["flip"][fit]
    splits = {"true environments": S["true_env"][fit], "ideal colour split": 1 - S["group"][fit],
              "ERM-error split": S["err"][fit].astype(int), "Fishr-EI (ours)": S["q"][fit]}
    out = {}
    for name, g in splits.items():
        meas = []
        for c in cs:
            r = np.where(dg == 1, c, 1 - c) - y
            v = np.array([r[g == k].var() for k in (0, 1)]); meas.append(((v - v.mean()) ** 2).sum())
        rho = [fl[g == k].mean() for k in (0, 1)]
        out[name] = (np.array(meas), 0.5 * (rho[1] - rho[0]) ** 2 * (2 * cs - 1) ** 2)
    return cs, out


def fig_mechanism():
    fig, axes = plt.subplots(2, 3, figsize=(13, 7.2))
    colours = {"true environments": DARK, "ideal colour split": MID, "ERM-error split": LIGHT, "Fishr-EI (ours)": RUST}
    for row, nz in enumerate((0.05, 0.25)):
        S = _mech(nz); fit = S["fit"]; fl = S["flip"][fit]; r = S["r"][fit].astype(float)
        ax = axes[row, 0]; bins = np.linspace(0, 1, 26)
        ax.hist(r[~fl] ** 2, bins=bins, color=LIGHT, density=True, label="clean labels")
        ax.hist(r[fl] ** 2, bins=bins, color=RUST, density=True, alpha=0.75, label="flipped labels")
        ax.set_yscale("log"); ax.set_xlabel("squared error (p - y)²"); ax.set_title(f"noise {nz}: flipped labels have large errors", loc="left", fontsize=10)
        ax.legend(frameon=False, fontsize=8)
        ax = axes[row, 1]; hr = S["heat_rows"]; H = np.log10(S["heat"] + 1e-6)
        order = np.concatenate([np.where((S["q"][hr] == g) & (S["flip"][hr] == f))[0] for g in (1, 0) for f in (True, False)])
        ax.imshow(H[order], aspect="auto", cmap="magma", vmin=-4, interpolation="nearest"); ax.set_yticks([])
        ax.set_xlabel("gradient coordinate (top 40)"); ax.set_title("log10 h; rows: small group (flipped, clean),\nthen large group (flipped, clean)", loc="left", fontsize=9)
        ax = axes[row, 2]; cs, out = penalty_curves(S)
        for name, (meas, closed) in out.items():
            ax.plot(cs, meas, color=colours[name], lw=2.2 if "Fishr-EI" in name else 1.3, label=name)
            ax.plot(cs, closed, color=colours[name], ls=":", lw=1)
        ax.set_yscale("symlog", linthresh=1e-6); ax.set_xlabel("confidence c of a shape-only predictor"); ax.set_ylabel("Fishr penalty")
        ax.set_title("solid: measured; dotted: predicted", loc="left", fontsize=10)
        if row == 0: ax.legend(frameon=False, fontsize=8)
    plt.tight_layout(); plt.show()


# ----------------------------------------------------------------------------- noise study
NOISE_SPLITS = ["true", "random", "erm_errors", "eiil", "fishr_ei", "erm"]


def noise_table():
    T = pd.read_csv(NS / "T1_table.csv")
    t = T.pivot_table(index=["dataset", "method"], columns="noise", values="mean").reset_index()
    t["_d"] = t.dataset.map(["waterbirds", "celebA", "civilcomments", "PACS"].index); t["_o"] = t.method.map(NOISE_SPLITS.index)
    t = t.sort_values(["_d", "_o"]).drop(columns=["_d", "_o"])
    t["dataset"] = t.dataset.map(DATASET); t["method"] = t.method.map(NAME)
    t.columns = ["dataset", "split"] + [f"noise {c:g}" for c in t.columns[2:]]
    return show(t, "Worst-group accuracy (PACS: held-out-domain accuracy), %, mean of 10 seeds", highlight=("split", NAME["fishr_ei"]))


def fig_noise():
    T = pd.read_csv(NS / "T1_table.csv")
    fig, axes = plt.subplots(1, 4, figsize=(15, 3.6))
    for ax, ds in zip(axes, ["waterbirds", "celebA", "civilcomments", "PACS"]):
        for m in ["true", "random", "erm_errors", "eiil", "fishr_ei"]:
            t = T[(T.dataset == ds) & (T.method == m)].sort_values("noise")
            ax.errorbar(t.noise, t["mean"], yerr=t["ci"], color=COL[m], marker="o", ms=4, capsize=2, lw=2.5 if m == "fishr_ei" else 1.2, label=NAME[m])
        ax.set_title(DATASET[ds], loc="left"); ax.set_xlabel("injected label noise")
    axes[0].set_ylabel("accuracy (%)"); axes[0].legend(frameon=False, fontsize=8); plt.tight_layout(); plt.show()


def rule_summary():
    H = pd.read_csv(NS / "H1_rule.csv")
    t = H.pivot_table(index=["dataset", "noise"], columns="comparison", values="p_holm").reset_index()
    d = H.pivot_table(index=["dataset", "noise"], columns="comparison", values="mean_diff").reset_index()
    met = (t["fishr_ei vs eiil"] < 0.05) & (t["fishr_ei vs erm_errors"] < 0.05) & (d["fishr_ei vs eiil"] > 0) & (d["fishr_ei vs erm_errors"] > 0)
    out = pd.DataFrame({"dataset": t.dataset.map(DATASET), "noise": t.noise, "vs EIIL (points)": d["fishr_ei vs eiil"],
                        "Holm p vs EIIL": t["fishr_ei vs eiil"], "vs ERM-error split (points)": d["fishr_ei vs erm_errors"],
                        "Holm p vs ERM errors": t["fishr_ei vs erm_errors"], "rule met": met.map({True: "yes", False: "no"})})
    out["_d"] = t.dataset.map(["waterbirds", "celebA", "civilcomments", "PACS"].index)
    out = out.sort_values(["_d", "noise"]).drop(columns="_d")
    return show(out, "The success rule applied to every setting of the noise study (exploratory)",
                formats={"Holm p vs EIIL": "{:.3f}", "Holm p vs ERM errors": "{:.3f}", "noise": "{:.2f}"}, highlight=("rule met", "yes"))


def flips_table(noise=0.10):
    H = pd.read_csv(NS / "H2_mechanism.csv")
    H = H[(H.noise == noise) & H.method.isin(["random", "erm_errors", "eiil", "fishr_ei"])]
    t = H.pivot_table(index="dataset", columns="method", values="share_in_small").reindex(["waterbirds", "celebA", "civilcomments", "PACS"])
    t = (100 * t[["random", "erm_errors", "eiil", "fishr_ei"]]).rename(columns=NAME).reset_index()
    t["dataset"] = t.dataset.map(DATASET)
    size = H[H.method == "fishr_ei"].set_index("dataset").frac_small.reindex(["waterbirds", "celebA", "civilcomments", "PACS"]).values
    t.insert(1, "Fishr-EI small group size (%)", 100 * size)
    return show(t, f"Share of the flipped labels that land in each split's small group (%), noise {noise:g}")


def enrichment_table():
    rows = []
    for ds in ("waterbirds", "celebA", "civilcomments"):
        dg = pd.read_csv(NS / f"{ds}_noise0.00" / "diagnostics.csv")
        f = pd.read_csv(NS / f"{ds}_noise0.00" / "final.csv").groupby(["method", "seed"]).metric.mean().unstack("method") * 100
        for m in ("erm_errors", "eiil", "fishr_ei"):
            g = dg[dg.method == m]
            rows.append({"dataset": DATASET[ds], "split": NAME[m], "small group (%)": 100 * g.frac_small.mean(),
                         "ERM errors in the small group (%)": 100 * g.errors_share_in_small.mean(),
                         "against the shortcut, small group (%)": 100 * g.minority_rate_small.mean(), "against the shortcut, large group (%)": 100 * g.minority_rate_large.mean(),
                         "enrichment (×)": (g.minority_rate_small / g.minority_rate_large).mean(), "gain over random (points)": (f[m] - f["random"]).mean()})
    return show(pd.DataFrame(rows), "No injected noise: what the small group contains, and what it gives (10 seeds)", highlight=("split", NAME["fishr_ei"]))


def fig_enrichment():
    fig, ax = plt.subplots(figsize=(6, 3.8))
    for ds, mk in (("waterbirds", "o"), ("celebA", "s"), ("civilcomments", "^")):
        dg = pd.read_csv(NS / f"{ds}_noise0.00" / "diagnostics.csv"); dg = dg[dg.method == "fishr_ei"].set_index("seed")
        f = pd.read_csv(NS / f"{ds}_noise0.00" / "final.csv").groupby(["method", "seed"]).metric.mean().unstack("method") * 100
        ax.scatter(dg.minority_rate_small / dg.minority_rate_large, (f.fishr_ei - f.random).loc[dg.index], marker=mk, label=DATASET[ds],
                   color=RUST if ds == "waterbirds" else (DARK if ds == "celebA" else MID))
    ax.axhline(0, color=LIGHT, ls="--"); ax.set_xscale("log"); ax.xaxis.set_minor_locator(plt.NullLocator())
    ax.set_xticks([1, 2, 5, 10]); ax.set_xticklabels(["1×", "2×", "5×", "10×"]); ax.set_xlabel("enrichment of the small group in examples against the shortcut")
    ax.set_ylabel("Fishr-EI minus random (points)"); ax.legend(frameon=False); plt.tight_layout(); plt.show()


# ----------------------------------------------------------------------------- explanations added for the report
def fig_toy():
    """Why the second moment: four gradients that EIIL cannot tell apart and Fishr-EI can."""
    g = np.array([[2, 0], [0, 2], [1, 1], [1, 1]], float)
    w = np.array([1, 1]); s = g @ w; h = ((g - g.mean(0)) ** 2).sum(1)
    col = [DARK, DARK, RUST, RUST]
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.3))
    ax[0].plot([0, 2], [2, 0], ls="--", color=LIGHT)
    for v, c in zip(g, col):
        ax[0].annotate("", xy=v, xytext=(0, 0), arrowprops=dict(arrowstyle="-|>", color=c, lw=2))
    ax[0].set_xlim(-0.1, 2.3); ax[0].set_ylim(-0.1, 2.3); ax[0].set_aspect("equal")
    ax[0].set_xlabel("gradient, coordinate 1"); ax[0].set_ylabel("coordinate 2"); ax[0].set_title("four per-example gradients", loc="left", fontsize=10)
    ax[0].text(1.15, 1.0, "examples 3, 4", color=RUST, fontsize=9); ax[0].text(1.35, 0.12, "example 1", fontsize=9); ax[0].text(0.08, 1.95, "example 2", fontsize=9)
    for a, v, title in ((ax[1], s, "EIIL sees one number each: all equal"), (ax[2], h, "Fishr-EI sees the spread h: two groups")):
        a.bar(range(1, 5), v, color=col); a.set_xticks(range(1, 5)); a.set_xlabel("example"); a.set_ylim(0, 2.4); a.set_title(title, loc="left", fontsize=10)
    plt.tight_layout(); plt.show()


def advantage_table(df):
    """How much of Fishr-EI's lead on Waterbirds is already there without the penalty."""
    from scipy.stats import wilcoxon
    c = pd.read_csv(RES / "controls" / "waterbirds_lambda0.csv")
    best = c.groupby(["method", "setting"]).val_wga.mean().reset_index().sort_values("val_wga").groupby("method").tail(1).set_index("method").setting
    wb = df[df.dataset == "waterbirds"]
    z = lambda m: 100 * c[(c.method == m) & (c.setting == best[m])].set_index("seed").worst_group_acc
    f = lambda m: 100 * wb[wb.method == m].set_index("seed").worst_group_acc
    rows = []
    for m in ("random", "erm_errors", "eiil", "true"):
        a, b = z("fishr_ei") - z(m), f("fishr_ei") - f(m)
        rows.append({"Fishr-EI against": NAME[m], "lead with λ = 0 (points)": a.mean(), "lead with the penalty (points)": b.mean(),
                     "added by the penalty (points)": (b - a).mean(), "p (added by the penalty)": wilcoxon(b - a).pvalue})
    return show(pd.DataFrame(rows), "Waterbirds: Fishr-EI's lead over each split, without and with Fishr's penalty (exploratory, uncorrected p)",
                formats={"p (added by the penalty)": "{:.3f}"})


def celeba_groups():
    f = pd.read_csv(NS / "celebA_noise0.00" / "final.csv")
    t = 100 * f.groupby("method")[["test_g0", "test_g1", "test_g2", "test_g3"]].mean()
    t = t.reindex(["erm", "random", "fishr_ei", "true"]); t.index = t.index.map(NAME)
    t.columns = ["man, not blond (with the shortcut)", "woman, not blond (against)", "man, blond (against)", "woman, blond (with the shortcut)"]
    return show(t.reset_index().rename(columns={"method": "split"}), "CelebA, no injected noise: test accuracy per group (%), mean of 10 seeds",
                highlight=("split", NAME["fishr_ei"]))


def against_erm():
    """Every setting of section 9 against plain ERM and the random split."""
    T = pd.read_csv(NS / "T1_table.csv").pivot_table(index=["dataset", "noise"], columns="method", values="mean")
    T = T.reindex(["waterbirds", "celebA", "civilcomments", "PACS"], level=0)
    out = pd.DataFrame({"ERM": T.erm, "random split": T.random, "true environments": T.true, "Fishr-EI (ours)": T.fishr_ei,
                        "true − random": T.true - T.random, "Fishr-EI − ERM": T.fishr_ei - T.erm}).reset_index()
    out["dataset"] = out.dataset.map(DATASET)
    return show(out, "Plain ERM against Fishr (worst group; PACS: held-out domain), %, mean of 10 seeds", formats={"noise": "{:.2f}"})


# ----------------------------------------------------------------------------- the two extra experiments
EX = RES / "extra"
LAM_NAME = {0.0: "0", 1e2: "10²", 1e3: "10³", 1e4: "10⁴"}


def _lam():
    d = pd.read_csv(EX / "cmnist_lambda_all.csv")
    return d.assign(step=d.lam.rank(method="dense").astype(int) - 1)


def _ci(s):
    return 2.262 * s.std() / np.sqrt(len(s))      # t, 10 seeds


def fig_lambda(figsize=(11, 3.7)):
    d = _lam(); erm = pd.read_csv(RES / "cmnist" / "erm_reference.csv").groupby("setting").test_acc.mean()
    fig, axes = plt.subplots(1, 2, figsize=figsize, sharey=True)
    for ax, nz in zip(axes, (0.05, 0.25)):
        for m, lab, c, ls in (("ideal_cor", "ideal colour split", MID, "--"), ("true", NAME["true"], DARK, "-"), ("eiil", "EIIL", COL["eiil"], ":"),
                              ("fishr_ei", NAME["fishr_ei"], RUST, "-")):
            g = d[(d.noise == nz) & (d.split == m)].groupby("step").test_acc
            ax.errorbar(range(5), 100 * g.mean(), yerr=100 * g.apply(_ci), color=c, ls=ls, marker="o", ms=4, capsize=2,
                        lw=2.5 if m == "fishr_ei" else 1.2, label=lab)
        ax.axhline(100 * erm[nz], color="#8C8C8C", lw=1, ls="-."); ax.text(4.1, 100 * erm[nz] + 1.5, "ERM", color="#6B6B6B", ha="right", fontsize=9)
        ax.set_xticks(range(5), ["0", "10²", "10³", "10⁴", "9·10⁴\n(paper)"]); ax.set_title(f"label noise {nz}", loc="left"); ax.set_xlabel("λ, the weight of Fishr's penalty")
    axes[0].set_ylabel("OOD test accuracy (%)"); axes[1].legend(frameon=False, fontsize=8, loc="lower right", bbox_to_anchor=(1, 0.1)); plt.tight_layout()
    return fig


def lambda_table():
    d = _lam(); d = d[d.split == "fishr_ei"]
    a = d.groupby(["noise", "step", "lam"]).agg(train=("train_acc", "mean"), test=("test_acc", "mean"), low=("collapsed", "sum")).reset_index()
    t = pd.DataFrame({"label noise": a.noise, "λ": [LAM_NAME.get(v, "9·10⁴ (paper)") for v in a.lam], "train acc. (%)": 100 * a.train, "OOD test acc. (%)": 100 * a.test,
                      "seeds below 60% in training": a.low.astype(int).astype(str) + "/10"})
    return show(t, "Colored MNIST: Fishr-EI with other values of λ (10 seeds). Exploratory: no λ is selected here", formats={"label noise": "{:.2f}"})


def _repair():
    return pd.read_csv(EX / "repair" / "table.csv"), pd.read_csv(EX / "repair" / "tests.csv"), pd.read_csv(EX / "repair" / "per_seed.csv")


def fig_repair(figsize=(7.5, 3.9)):
    _, _, s = _repair()
    fig, ax = plt.subplots(figsize=figsize)
    for m, v, lab, c, ls, lw in (("random", "filter", "random split", COL["random"], "-", 1.3), ("erm", "filter", "ERM", DARK, ":", 1.5),
                                 ("erm_errors", "filter", "ERM-error split", "#9A7B4F", "-", 1.3), ("eiil", "filter", "EIIL", "#4A6FA5", "-", 1.3),
                                 ("fishr_ei", "filter", "Fishr-EI", RUST, "-", 2.8), ("fishr_ei", "original", "Fishr-EI without filter", RUST, "--", 1.8)):
        g = s[(s.method == m) & (s.variant == v)].groupby("noise").worst_group_acc
        ax.errorbar(range(4), g.mean(), yerr=g.apply(_ci), color=c, ls=ls, lw=lw, marker="o", ms=4, capsize=2, label=lab)
    ax.set_xticks(range(4), ["0%", "5%", "10%", "25%"]); ax.set_xlabel("flipped training labels"); ax.set_ylabel("worst-group accuracy (%)")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left", bbox_to_anchor=(1, 1), title="with the filter, except dashed")
    plt.tight_layout()
    return fig


def repair_table():
    r, _, _ = _repair()
    r["acc"] = [f"{m:.1f}" + (f" ({100 * k:.0f}%)" if k > 0 else "") for m, k in zip(r["mean"], r.rho)]
    cols = {"Fishr-EI": ("fishr_ei", "original"), "Fishr-EI by class": ("fishr_ei", "class"), "Fishr-EI + filter": ("fishr_ei", "filter"),
            "Fishr-EI + filter, by class": ("fishr_ei", "filter + class"), "EIIL + filter": ("eiil", "filter"), "ERM errors + filter": ("erm_errors", "filter"),
            "random + filter": ("random", "filter"), "ERM + filter": ("erm", "filter"), "true environments": ("true", "original")}
    t = pd.DataFrame({k: r[(r.method == m) & (r.variant == v)].set_index("noise").acc for k, (m, v) in cols.items()}).rename_axis("label noise").reset_index()
    return show(t, "Waterbirds: worst-group accuracy (%), mean of 10 seeds. In brackets, the fraction of examples removed, when validation chose to remove any",
                formats={"label noise": "{:.2f}"})


def repair_tests():
    _, t, _ = _repair()
    t = t[t.family == "primary"].copy()
    t["improved"] = t.wins.astype(str) + "/10"
    t = t[["variant", "noise", "diff", "improved", "p", "p_holm"]].sort_values(["variant", "noise"])
    t.columns = ["repair", "label noise", "gain over Fishr-EI (points)", "seeds improved", "p (Wilcoxon)", "p (Holm, 12 tests)"]
    return show(t, "Each repair against the original Fishr-EI", formats={"label noise": "{:.2f}", "gain over Fishr-EI (points)": "{:+.1f}", "p (Wilcoxon)": "{:.3f}", "p (Holm, 12 tests)": "{:.3f}"})
