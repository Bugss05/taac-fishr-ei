from pathlib import Path
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy import stats
OUT = str(Path(__file__).resolve().parents[1] / "figures") + "/"
INK="#3F3F3F"; RUST="#BE5634"
COL={"true":"#222222","random":"#A9A9A9","erm_errors":"#6B6B6B","eiil":"#3F3F3F","fishr_ei":RUST,
     "erm":"#A9A9A9","erm_control":"#C9C9C9"}
LAB={"true":"true envs","random":"random","erm_errors":"ERM errors","eiil":"EIIL","fishr_ei":"Fishr-EI (ours)",
     "erm":"ERM","erm_control":"ERM, stopped\nat step 300"}
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":13,"axes.edgecolor":INK,"axes.labelcolor":INK,
    "xtick.color":INK,"ytick.color":INK})
def ci(x): x=np.asarray(x); return stats.t.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x))
def clean(ax):
    for s in ("top","right"): ax.spines[s].set_visible(False)
    ax.grid(axis="y",color="#E3E3E3",lw=.8); ax.set_axisbelow(True)

# F1: CMNIST test vs noise
d=pd.read_csv("results/raw/cmnist.csv"); d["setting"]=d.setting.astype(float)
xs=[0.05,0.10,0.25]; fig,ax=plt.subplots(figsize=(8.6,5.2))
ceil={0.05:95,0.10:90,0.25:75}
ax.plot(xs,[ceil[x] for x in xs],ls=":",color="#A9A9A9",lw=1.2); ax.text(0.252,75,"ceiling",color="#6B6B6B",fontsize=10,va="center")
for m in ["true","random","erm_errors","eiil","fishr_ei"]:
    mu=[100*d[(d.method==m)&(d.setting==x)].test_acc.mean() for x in xs]
    e=[100*ci(d[(d.method==m)&(d.setting==x)].test_acc) for x in xs]
    lw=3 if m=="fishr_ei" else 1.8; ls="--" if m in("true","random") else "-"
    ax.errorbar(xs,mu,yerr=e,color=COL[m],lw=lw,ls=ls,marker="o",ms=6,capsize=3,zorder=4 if m=="fishr_ei" else 3)
    off={"true":2,"random":-5,"erm_errors":-4,"eiil":2,"fishr_ei":-5}[m]
    ax.text(0.256,mu[-1]+off,f"{LAB[m]} {mu[-1]:.1f}",color=COL[m],fontsize=11,va="center",weight="bold" if m=="fishr_ei" else None)
ax.set_xticks(xs); ax.set_xticklabels(["0.05","0.10","0.25"]); ax.set_xlim(0.035,0.31); ax.set_ylim(0,100)
ax.set_xlabel("Label noise"); ax.set_ylabel("OOD test accuracy (%)"); clean(ax)
fig.tight_layout(); fig.savefig(OUT+"cmnist_noise.png",dpi=220); plt.close(fig)

# dot plot helper
def dots(df,methods,col,fname,ylabel,ylim,w=8.6,h=5.2,hl="fishr_ei"):
    fig,ax=plt.subplots(figsize=(w,h)); rng=np.random.default_rng(0)
    for i,m in enumerate(methods):
        v=100*df[df.method==m][col].values; mu=v.mean(); c=COL[m]
        ax.scatter(i+rng.uniform(-.12,.12,len(v)),v,s=22,color=c,alpha=.6,edgecolors="none")
        ax.plot([i-.22,i+.22],[mu,mu],color=c,lw=3)
        ax.text(i+.27,mu,f"{mu:.1f}",color=c,fontsize=12,va="center",weight="bold" if m==hl else None)
    ax.set_xticks(range(len(methods))); ax.set_xticklabels([LAB[m] for m in methods],fontsize=11)
    ax.set_ylim(*ylim); ax.set_ylabel(ylabel); ax.set_xlim(-.5,len(methods)-.3); clean(ax)
    fig.tight_layout(); fig.savefig(OUT+fname,dpi=220); plt.close(fig)
w=pd.read_csv("results/raw/waterbirds.csv")
dots(w,["erm","random","erm_errors","eiil","true","fishr_ei"],"worst_group_acc","wb_wga.png","Worst-group test accuracy (%)",(55,80))
dots(w,["erm","erm_control","random","true"],"worst_group_acc","wb_limitation.png","Worst-group test accuracy (%)",(45,80),w=7.2,h=5.0,hl=None)
print("ok")
