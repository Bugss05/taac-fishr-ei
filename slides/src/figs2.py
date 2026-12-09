from pathlib import Path
"""Figures for the reworked final deck. Run from the repo root (taac-fishr-ei)."""
import struct, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image

OUT = str(Path(__file__).resolve().parents[1] / "figures") + "/"
INK, RUST, MID, LIGHT, DARK = "#3F3F3F", "#BE5634", "#6B6B6B", "#A9A9A9", "#222222"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "axes.edgecolor": INK, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK})
def clean(ax, grid="y"):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    if grid: ax.grid(axis=grid, color="#E3E3E3", lw=.8); ax.set_axisbelow(True)

# ---------------------------------------------------------------- digits (MNIST, 14x14, red/green as in Arjovsky et al.)
R = __import__("os").path.expanduser("~/datasets/mnist/MNIST/raw/")
with open(R + "t10k-images-idx3-ubyte", "rb") as f: _, n, h, w = struct.unpack(">IIII", f.read(16)); X = np.frombuffer(f.read(), np.uint8).reshape(n, h, w)
with open(R + "t10k-labels-idx1-ubyte", "rb") as f: f.read(8); Y = np.frombuffer(f.read(), np.uint8)
GREEN, RED = (75, 175, 60), (215, 75, 40)
def digit(i, col, scale=10):
    x = X[i][::2, ::2].astype(float) / 255.0
    img = np.zeros((14, 14, 3)); img[..., 0] = x * col[0]; img[..., 1] = x * col[1]; img[..., 2] = x * col[2]
    return Image.fromarray(img.astype(np.uint8)).resize((14 * scale, 14 * scale), Image.NEAREST)
pick = []
for d in [3, 7, 1, 8, 0, 5, 2, 9]:
    pick.append(int(np.where(Y == d)[0][4]))
def strip(rule, fname):
    tiles = [digit(i, rule(Y[i], k)) for k, i in enumerate(pick)]
    W = len(tiles) * 140 + (len(tiles) - 1) * 14
    im = Image.new("RGB", (W, 140), (255, 255, 255))
    for k, t in enumerate(tiles): im.paste(t, (k * 154, 0))
    im.save(OUT + fname)
# train: small digits (<5) green, large red, one exception; test: reversed
strip(lambda y, k: (GREEN if y < 5 else RED) if k != 6 else RED, "digits_train.png")
strip(lambda y, k: (RED if y < 5 else GREEN) if k != 3 else RED, "digits_test.png")
i3 = pick[0]; digit(i3, RED, 16).save(OUT + "digit_red.png"); digit(i3, GREEN, 16).save(OUT + "digit_green.png")

# ---------------------------------------------------------------- reproduction (official script, 10 restarts, noise 0.25)
rep = [("ERM", 14.0, .7, 14.1, .6), ("IRM", 65.6, 1.8, 65.7, 1.9), ("V-REx", 67.2, 1.5, 67.2, 1.6), ("Fishr", 69.5, 1.0, 69.4, 1.0)]
fig, ax = plt.subplots(figsize=(7.6, 4.2))
for k, (m, pm, ps, om, os_) in enumerate(rep):
    y = len(rep) - 1 - k; c = RUST if m == "Fishr" else INK
    ax.errorbar(pm, y + .14, xerr=ps, fmt="o", color=LIGHT, ms=7, capsize=3)
    ax.errorbar(om, y - .14, xerr=os_, fmt="o", color=c, ms=7, capsize=3)
    ax.text(om + 3.2, y - .14, f"{om:.1f}", va="center", color=c, fontsize=12, weight="bold")
    ax.text(pm + 3.2, y + .14, f"{pm:.1f}", va="center", color=LIGHT, fontsize=11)
ax.axvline(75, color=LIGHT, ls=":", lw=1.2); ax.text(75.5, 3.45, "ceiling 75", color=MID, fontsize=10)
ax.set_yticks(range(4)); ax.set_yticklabels([r[0] for r in rep][::-1], fontsize=13)
ax.set_xlim(0, 85); ax.set_ylim(-.6, 3.7); ax.set_xlabel("OOD test accuracy (%)")
ax.scatter([], [], color=LIGHT, label="paper (Table 2)"); ax.scatter([], [], color=INK, label="ours, official code")
ax.legend(frameon=False, loc="lower left", fontsize=11); clean(ax, "x")
fig.tight_layout(); fig.savefig(OUT + "repro.png", dpi=220); plt.close(fig)

# ---------------------------------------------------------------- EIIL at low noise (our grid, 10 seeds, noise 0.05)
raw = pd.read_csv("results/raw/cmnist.csv"); raw["setting"] = raw.setting.astype(float)
erm = pd.read_csv("results/cmnist/erm_reference.csv")
m05 = lambda m: 100 * raw[(raw.method == m) & (raw.setting == 0.05)].test_acc.mean()
vals = [("ERM", 100 * erm[erm.setting == 0.05].test_acc.mean(), LIGHT), ("Fishr,\ntrue envs", m05("true"), DARK),
        ("Fishr,\nEIIL split", m05("eiil"), MID)]
fig, ax = plt.subplots(figsize=(5.6, 4.4))
for k, (n_, v, c) in enumerate(vals):
    ax.bar(k, v, color=c, width=.62); ax.text(k, v + 1.8, f"{v:.1f}", ha="center", fontsize=13, weight="bold", color=c)
ax.set_xticks(range(3)); ax.set_xticklabels([v[0] for v in vals], fontsize=12); ax.set_ylim(0, 100)
ax.set_ylabel("OOD test accuracy (%)"); clean(ax)
fig.tight_layout(); fig.savefig(OUT + "eiil_low_noise.png", dpi=220); plt.close(fig)

# ---------------------------------------------------------------- diagnostic: flipped labels per group, and train accuracy per seed
dg = pd.read_csv(Path(__file__).resolve().parents[2] / "results" / "cmnist" / "diag_sweep.csv")
fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.4), sharey=True)
for ax, nz in zip(axes, [0.05, 0.25]):
    sub = dg[dg.noise == nz].groupby("split")[["label_flip_g1", "label_flip_g0"]].mean()
    rows = [("ideal colour\nsplit", "ideal_cor", MID), ("Fishr-EI", "fishr_ei", RUST)]
    for k, (lab, s, c) in enumerate(rows):
        a, b = 100 * sub.loc[s, "label_flip_g1"], 100 * sub.loc[s, "label_flip_g0"]
        ax.bar(k - .19, a, .36, color=c); ax.bar(k + .19, b, .36, color=c, alpha=.35)
        ax.text(k - .19, a + 1.5, f"{a:.0f}%", ha="center", fontsize=12, weight="bold", color=c)
        ax.text(k + .19, b + 1.5, f"{b:.0f}%" if b >= 1 else f"{b:.1f}%", ha="center", fontsize=12, color=c)
    ax.axhline(100 * nz, color=LIGHT, ls=":", lw=1.2); ax.text(1.62, 100 * nz + 1.2, f"noise {nz:.2f}", color=MID, fontsize=10, ha="right")
    ax.set_xticks(range(2)); ax.set_xticklabels([r[0] for r in rows], fontsize=12); ax.set_title(f"label noise {nz:.2f}", fontsize=12, color=MID)
    ax.set_xlim(-.6, 1.7); clean(ax)
axes[0].set_ylabel("flipped labels in the group (%)"); axes[0].set_ylim(0, 60)
from matplotlib.patches import Patch
axes[1].legend(handles=[Patch(color=INK, label="small group"), Patch(color=INK, alpha=.35, label="large group")], frameon=False, fontsize=11, loc="upper left")
fig.tight_layout(); fig.savefig(OUT + "diag_flips.png", dpi=220); plt.close(fig)

fig, ax = plt.subplots(figsize=(7.4, 4.4)); rng = np.random.default_rng(1)
order = [("true", "true envs", DARK), ("ideal_cor", "ideal colour split", MID), ("fishr_ei", "Fishr-EI", RUST)]
for k, (s, lab, c) in enumerate(order):
    for j, nz in enumerate([0.05, 0.25]):
        v = 100 * dg[(dg.noise == nz) & (dg.split == s)].train_acc.values; x = k + (j - .5) * .36
        ax.scatter(x + rng.uniform(-.06, .06, len(v)), v, s=26, color=c, alpha=.75 if j else .45, edgecolors="none")
        nc = int((v < 60).sum()); ax.text(x, 98, f"{nc}/10", ha="center", fontsize=11, color=c, weight="bold" if nc else None)
ax.axhline(60, color=INK, ls="--", lw=1); ax.text(-.55, 61, "collapse threshold: train < 60%", fontsize=10, color=INK, va="bottom")
ax.set_xticks([k + d for k in range(3) for d in (-.18, .18)]); ax.set_xticklabels(["0.05", "0.25"] * 3, fontsize=10)
for k, (_, lab, c) in enumerate(order): ax.text(k, 30, lab, ha="center", fontsize=12, color=c, weight="bold")
ax.set_ylim(28, 102); ax.set_xlim(-.6, 2.6); ax.set_ylabel("train accuracy (%)"); clean(ax)
fig.tight_layout(); fig.savefig(OUT + "diag_collapse.png", dpi=220); plt.close(fig)
for f in ["digits_train", "digits_test", "repro", "eiil_low_noise", "diag_flips", "diag_collapse"]:
    print(f, Image.open(OUT + f + ".png").size)
