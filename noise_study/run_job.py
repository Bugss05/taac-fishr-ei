"""Um trabalho do estudo de ruído: (dataset, ruído) -> 5 divisões x grelha (lambda, l2) x seeds.

Protocolo igual ao da grelha principal do Waterbirds (waterbirds/run_grid.py):
  1. ERM de referência por seed com as etiquetas COM ruído; l2 escolhido na validação limpa.
  2. Divisões do treino: true, random, erm_errors, eiil (candidatos de inferência), fishr_ei.
     (DomainBed: true = os domínios de treino, 3 ambientes; sai um domínio de cada vez.)
  3. Fishr em cada divisão, a grelha toda de uma vez na GPU (trainer.train_batched).
  4. Escolha por divisão: maior métrica de validação média nas seeds (worst-group no binário,
     exatidão de validação dos domínios de treino no DomainBed). O teste só é lido para reportar.
Diagnóstico por seed e divisão: tamanho do grupo pequeno, pureza, etiquetas trocadas em cada
grupo, concordância com a divisão pelos erros. Mecanismo (seed 0): resíduos, heatmap de h e
penalização vs temperatura (mechanism.npz, desenhado por mechanism.py).

À prova de erros: cada seed e cada divisão em try/except (o erro fica no log e no CSV, o resto
continua); cada seed é gravada quando acaba (escrita atómica) e --resume salta as feitas.

    python noise_study/run_job.py --dataset waterbirds --noise 0.10
    python noise_study/run_job.py --dataset PACS --noise 0 --resume
    python noise_study/run_job.py --dataset celebA --noise 0.10 --smoke      # minúsculo, para testar
"""
import argparse
import json
import logging
import os
import platform
import subprocess
import sys
import time
import traceback
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from noise_study import datasets as dsets  # noqa: E402
from noise_study.datasets import DEV  # noqa: E402
from noise_study.trainer import (penalty_vs_temperature, per_example_grads, predict,  # noqa: E402
                                 train_batched)
from shared.fishr_ei import infer_envs, partition_purity  # noqa: E402
from waterbirds.eiil import eiil_split  # noqa: E402
from waterbirds.train_last_layer import make_envs  # noqa: E402

LAMBDAS = [1e2, 1e3, 1e4, 1e5, 1e6]
L2S = [1e-3, 1e-2, 1e-1]
REF_L2S = [1e-4, 1e-3, 1e-2, 1e-1]
EIIL_CANDIDATES = [(2000, 1e-2), (10000, 1e-3)]
log = logging.getLogger("job")


# ----------------------------------------------------------------------------- utilitários
def setup_logging(path, verbose):
    log.setLevel(logging.DEBUG)
    fmt = logging.Formatter("%(asctime)s %(levelname)-5s %(message)s", "%Y-%m-%d %H:%M:%S")
    for h in (logging.FileHandler(path, encoding="utf-8"), logging.StreamHandler(sys.stdout)):
        h.setFormatter(fmt)
        h.setLevel(logging.DEBUG if verbose else logging.INFO)
        log.addHandler(h)
    warnings.simplefilter("ignore")


def atomic_csv(df, path):
    tmp = path.with_suffix(".tmp")
    df.to_csv(tmp, index=False)
    os.replace(tmp, path)


def atomic_json(obj, path):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str))
    os.replace(tmp, path)


def git_commit():
    try:
        c = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True,
                                    stderr=subprocess.DEVNULL).strip()
        return c + ("-dirty" if subprocess.call(["git", "diff", "--quiet"], cwd=ROOT) else "")
    except Exception:
        return "?"


def gpu_mem():
    if DEV != "cuda":
        return ""
    try:
        return f"GPU {torch.cuda.memory_allocated() / 2**30:.1f}/{torch.cuda.max_memory_allocated() / 2**30:.1f} GiB"
    except Exception:
        return ""


def group_acc(pred, y, g, n_groups=4):
    c = (pred == y).astype(float)
    return np.array([c[g == k].mean() if (g == k).any() else np.nan for k in range(n_groups)])


def metrics(D, P_tr, P_va, P_te, k):
    """Métricas da configuração k a partir das predições (K, N)."""
    out = dict(train_acc=float((P_tr[k] == D["ytr"]).mean()),
               train_acc_clean=float((P_tr[k] == D["ytr_clean"]).mean()))
    if D["kind"] == "binary":
        te_g = group_acc(P_te[k], D["yte"], D["gte"])
        va_g = group_acc(P_va[k], D["yva"], D["gva"])
        out.update(metric=float(np.nanmin(te_g)), val_metric=float(np.nanmin(va_g)),
                   worst_group_acc=float(np.nanmin(te_g)), test_acc=float(np.nansum(te_g * D["train_w"])),
                   test_acc_unweighted=float((P_te[k] == D["yte"]).mean()),
                   **{f"test_g{j}": float(te_g[j]) for j in range(4)})
    else:
        out.update(metric=float((P_te[k] == D["yte"]).mean()), val_metric=float((P_va[k] == D["yva"]).mean()),
                   test_acc=float((P_te[k] == D["yte"]).mean()))
    return out


def load(dataset, noise, seed, smoke, test_domain=None):
    if dsets.DATASETS[dataset]["kind"] == "binary":
        return dsets.load_binary(dataset, noise, seed, smoke)
    return dsets.load_domainbed(dataset, test_domain, noise, seed, smoke)


# ----------------------------------------------------------------------------- passos
def references(dataset, noise, seeds, args, test_domain):
    """ERM de referência por seed (as 4 l2 em paralelo); l2 escolhido na validação, média das seeds."""
    t0, models, val = time.time(), {}, {l2: [] for l2 in REF_L2S}
    for seed in seeds:
        D = load(dataset, noise, seed, args.smoke, test_domain)
        W, b, ok = train_batched(D["Xtr"], D["Ytr"], np.zeros(len(D["ytr"]), int), [0.0] * len(REF_L2S),
                                 REF_L2S, seed, args.steps, args.anneal, args.bs, args.lr, D["C"], method="erm")
        P_va = predict(D["Xva"], W, b, D["C"])
        for k, l2 in enumerate(REF_L2S):
            if D["kind"] == "binary":
                v = np.nanmin(group_acc(P_va[k], D["yva"], D["gva"]))
            else:
                v = (P_va[k] == D["yva"]).mean()
            val[l2].append(float(v) if ok[k] else np.nan)
            models[(seed, l2)] = (W[k].clone(), b[k].clone())
        del D
    best = max(REF_L2S, key=lambda l: np.nan_to_num(np.nanmean(val[l]) if np.isfinite(val[l]).any() else -1, nan=-1))
    log.info(f"  ERM de referência: l2 = {best:g}  (val por l2: "
             + ", ".join(f"{k:g}: {np.nanmean(v):.3f}" for k, v in val.items()) + f")  [{time.time() - t0:.0f}s]")
    return {s: models[(s, best)] for s in seeds}, best


def diag_split(split, D, errs):
    s = np.asarray(split).astype(np.int64)
    out = dict(n_envs=int(len(np.unique(s))))
    if out["n_envs"] > 2:          # ambientes verdadeiros do DomainBed: só descritivo
        return out
    if s.mean() > 0.5:
        s = 1 - s
    ok = 0 < s.sum() < len(s)
    out.update(frac_small=float(s.mean()), failed=not ok)
    if not ok:
        return out
    fl = D["flip"]
    out.update(flip_rate_small=float(fl[s == 1].mean()), flip_rate_large=float(fl[s == 0].mean()),
               share_of_flipped_in_small=float(s[fl].mean()) if fl.any() else np.nan,
               errors_share_in_small=float(s[errs == 1].mean()) if errs.any() else np.nan,
               agree_with_erm_errors=float(max((s == errs).mean(), (s != errs).mean())))
    if D["kind"] == "binary":
        agree = (D["ytr_clean"] == D["atr"]).astype(np.int8)
        out.update(purity=float(partition_purity(s, agree)),
                   minority_rate_small=float((agree[s == 1] == 0).mean()),
                   minority_rate_large=float((agree[s == 0] == 0).mean()))
    return out


def make_splits(D, grads, theta, pred, seed, args):
    n = len(D["ytr"])
    errs = (pred != D["ytr"]).astype(np.int8)
    sp = {}
    if D["kind"] == "binary":
        sp["true"] = make_envs(D["gtr"], seed, "true", 0.9)
    else:
        sp["true"] = D["env_true"]
    sp["random"] = make_envs(np.zeros(n, int), seed, "random", 0.9)
    sp["erm_errors"] = errs
    t0 = time.time()
    _, s, info = infer_envs(grads, None, n_steps=100, seed=seed, return_info=True)
    sp["fishr_ei"] = s
    log.debug(f"    fishr_ei: {time.time() - t0:.1f}s, recomeço {info.get('best_restart')}, "
              f"passos {info.get('steps')}, grupo pequeno {info.get('min_group_fraction', 0):.3f}")
    for steps, lr in args.eiil_candidates:
        t0 = time.time()
        s, obj = eiil_split(grads, theta, steps, lr, seed, DEV)
        sp[f"eiil|steps={steps},lr={lr:g}"] = s
        log.debug(f"    eiil steps={steps} lr={lr:g}: {time.time() - t0:.1f}s, grupo 1 = {s.mean():.3f}")
    return sp, errs


def run_seed(dataset, noise, seed, ref, ref_l2, args, test_domain, out_dir, mech):
    D = load(dataset, noise, seed, args.smoke, test_domain)
    C = D["C"]
    w0, b0 = ref
    base = dict(dataset=dataset, noise=noise, seed=seed, test_domain=test_domain if test_domain is not None else "")
    rows, diag, preds = [], [], {}
    g, theta = per_example_grads(D["Xtr"], D["Ytr"], w0, b0, C)
    grads = g.float().cpu().numpy()
    theta = theta.float().cpu().numpy()
    del g
    pred = predict(D["Xtr"], w0[None], b0[None], C)[0]
    Wr, br = w0[None], b0[None]
    m = metrics(D, predict(D["Xtr"], Wr, br, C), predict(D["Xva"], Wr, br, C), predict(D["Xte"], Wr, br, C), 0)
    rows.append(dict(base, method="erm", setting=f"l2={ref_l2:g}", infer="", **m))
    log.info(f"  seed {seed}: ERM ref  treino {m['train_acc']:.3f}  val {m['val_metric']:.3f}  teste {m['metric']:.3f}  "
             f"| {D['Xtr'].shape[0]} exemplos, {grads.shape[1]} dims | {gpu_mem()}")

    sp, errs = make_splits(D, grads, theta, pred, seed, args)
    if mech is not None and seed == mech["seed"]:
        try:
            mechanism_data(D, grads, sp, errs, out_dir, args)
        except Exception:
            log.warning("  mecanismo falhou (continua):\n" + traceback.format_exc())
    del grads

    cfg = [(lam, l2) for lam in args.lambdas for l2 in args.l2s]
    for key, split in sp.items():
        method, infer = key.split("|")[0], (key.split("|")[1] if "|" in key else "")
        t0 = time.time()
        try:
            dg = diag_split(split, D, errs)
            diag.append(dict(base, method=method, infer=infer, **dg))
            if dg.get("failed"):
                log.warning(f"    {method:10s} {infer}: grupo vazio, não treina")
                for lam, l2 in cfg:
                    rows.append(dict(base, method=method, setting=f"lambda={lam:g},l2={l2:g}", infer=infer, error="grupo vazio"))
                continue
            W, b, ok = train_batched(D["Xtr"], D["Ytr"], np.asarray(split), [c[0] for c in cfg], [c[1] for c in cfg],
                                     seed, args.steps, args.anneal, args.bs, args.lr, C,
                                     log=log.debug if args.verbose else None, tag=f"{method:10s}")
            P_tr, P_va, P_te = predict(D["Xtr"], W, b, C), predict(D["Xva"], W, b, C), predict(D["Xte"], W, b, C)
            preds[key] = P_te.astype(np.int8)
            best_v = -1
            for k, (lam, l2) in enumerate(cfg):
                setting = f"lambda={lam:g},l2={l2:g}"
                if not ok[k]:
                    rows.append(dict(base, method=method, setting=setting, infer=infer, error="NaN"))
                    continue
                mk = metrics(D, P_tr, P_va, P_te, k)
                rows.append(dict(base, method=method, setting=setting, infer=infer,
                                 partition_purity=dg.get("purity", np.nan), **mk))
                best_v = max(best_v, mk["val_metric"])
            log.info(f"    {method:10s} {infer:18s} grupo pequeno {dg.get('frac_small', float('nan')):.3f}  "
                     f"trocadas peq/gr {dg.get('flip_rate_small', float('nan')):.3f}/{dg.get('flip_rate_large', float('nan')):.3f}  "
                     f"melhor val {best_v:.3f}  configs ok {int(ok.sum())}/{len(cfg)}  [{time.time() - t0:.1f}s]")
        except Exception:
            tb = traceback.format_exc()
            log.error(f"    {method} {infer} FALHOU (as outras divisões continuam):\n{tb}")
            for lam, l2 in cfg:
                rows.append(dict(base, method=method, setting=f"lambda={lam:g},l2={l2:g}", infer=infer,
                                 error=tb.strip().splitlines()[-1][:200]))
            if DEV == "cuda":
                torch.cuda.empty_cache()
    np.savez_compressed(out_dir / f"preds_{seed}{'' if test_domain is None else f'_d{test_domain}'}.npz",
                        yte=D["yte"], **({"ate": D["ate"]} if D["kind"] == "binary" else {}),
                        **{k.replace("|", "__").replace("=", "-").replace(",", "_"): v for k, v in preds.items()},
                        settings=np.array([f"lambda={l:g},l2={r:g}" for l, r in cfg]))
    return rows, diag


def mechanism_data(D, grads, sp, errs, out_dir, args):
    """Dados do mecanismo (seed 0): resíduos, heatmap de h por bloco, penalização vs temperatura."""
    t0 = time.time()
    C = D["C"]
    rs = np.random.RandomState(0)
    if C == 1:
        resid2 = grads[:, -1] ** 2
    else:
        resid2 = (grads[:, -C:] ** 2).sum(1)
    q = np.asarray(sp["fishr_ei"]).astype(np.int64)
    if q.mean() > 0.5:
        q = 1 - q
    gbar = grads.mean(0)
    h_mean = ((grads - gbar) ** 2).mean(0)
    top = np.argsort(-h_mean)[:40]
    if D["noise"] > 0:
        attr, attr_names = D["flip"].astype(int), ("clean", "flipped")
    elif D["kind"] == "binary":
        attr, attr_names = (D["ytr_clean"] != D["atr"]).astype(int), ("majority", "minority")
    else:
        attr, attr_names = (D["env_true"] == 0).astype(int), ("other domains", "domain 1")
    rows, blocks = [], []
    for gv, gname in ((1, "small group"), (0, "large group")):
        for av in (1, 0):
            idx = np.where((q == gv) & (attr == av))[0]
            take = rs.choice(idx, min(120, len(idx)), replace=False) if len(idx) else idx
            rows.append(take)
            blocks.append(f"{gname}|{attr_names[av]}|{len(take)}")
    rows = np.concatenate(rows).astype(int)
    H = ((grads[rows][:, top] - gbar[top]) ** 2).astype(np.float32)

    # preditor fixo para a curva: ERM treinado nas etiquetas LIMPAS (l2 = 1e-2), escalado por t
    yc = torch.as_tensor(D["ytr_clean"], device=DEV, dtype=torch.float32 if C == 1 else torch.long)
    W, b, _ = train_batched(D["Xtr"], yc, np.zeros(len(yc), int), [0.0], [1e-2], 0, args.steps, args.anneal,
                            args.bs, args.lr, C, method="erm")
    temps = np.linspace(0, 2, 21)
    curves = {}
    for key in ("true", "random", "erm_errors", "fishr_ei"):
        try:
            curves[key] = penalty_vs_temperature(D["Xtr"], D["Ytr"], W[0], b[0], C, sp[key], temps)
        except Exception:
            log.warning(f"  curva {key} falhou:\n" + traceback.format_exc())
    eiil_keys = [k for k in sp if k.startswith("eiil")]
    if eiil_keys:
        try:
            curves["eiil"] = penalty_vs_temperature(D["Xtr"], D["Ytr"], W[0], b[0], C, sp[eiil_keys[-1]], temps)
        except Exception:
            pass
    np.savez_compressed(out_dir / "mechanism.npz", resid2=resid2.astype(np.float32), flip=D["flip"],
                        attr=attr, attr_names=np.array(attr_names), q=q, errs=errs, H=H, blocks=np.array(blocks),
                        temps=temps, curve_names=np.array(list(curves)),
                        curves=np.array([curves[k] for k in curves]) if curves else np.zeros((0, len(temps))),
                        noise=D["noise"], dataset=D["name"], h_resid_corr=float(np.corrcoef(
                            ((grads - gbar) ** 2).sum(1), resid2)[0, 1]))
    log.info(f"  mecanismo gravado ({time.time() - t0:.0f}s)")


def select(grid):
    chosen = {}
    for method, g in grid[grid["val_metric"].notna()].groupby("method"):
        st = g.groupby(["infer", "setting"], dropna=False)["val_metric"].agg(["mean", "count"])
        st = st[st["count"] == st["count"].max()]
        infer, setting = st["mean"].idxmax()
        chosen[method] = dict(infer="" if pd.isna(infer) else infer, setting=setting,
                              val_mean=float(st["mean"].max()), n_seeds=int(st["count"].max()))
    return chosen


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, choices=list(dsets.DATASETS))
    ap.add_argument("--noise", type=float, required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=list(range(10)))
    ap.add_argument("--steps", type=int, default=1000)
    ap.add_argument("--anneal", type=int, default=300)
    ap.add_argument("--bs", type=int, default=256)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--lambdas", type=float, nargs="+", default=LAMBDAS)
    ap.add_argument("--l2s", type=float, nargs="+", default=L2S)
    ap.add_argument("--eiil", choices=["both", "long"], default="both")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--smoke", action="store_true", help="dados minúsculos, 2 seeds, poucos passos")
    ap.add_argument("--allow-cpu", action="store_true")
    ap.add_argument("--quiet", dest="verbose", action="store_false")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    args.eiil_candidates = EIIL_CANDIDATES if args.eiil == "both" else [(10000, 1e-3)]
    if args.smoke:
        args.seeds, args.steps, args.anneal = args.seeds[:2], 60, 20
        args.eiil_candidates = [(100, 1e-2)]

    if sys.platform == "win32":   # o Windows não suspende enquanto este processo corre
        try:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
        except Exception:
            pass

    root_out = Path(args.out) if args.out else ROOT / "results" / ("noise_study_smoke" if args.smoke else "noise_study")
    tag = f"{args.dataset}_noise{args.noise:.2f}"
    out = root_out / tag
    out.mkdir(parents=True, exist_ok=True)
    setup_logging(out / "run.log", args.verbose)
    if DEV != "cuda" and not args.allow_cpu:
        log.error("Sem GPU (torch.cuda.is_available() = False). Ativa o ambiente ROCm ou usa --allow-cpu.")
        sys.exit(2)
    if not dsets.available(args.dataset):
        log.error(f"Sem features para {args.dataset} em {dsets.feats_dir(args.dataset)}: correr prepare primeiro.")
        sys.exit(3)

    manifest = dict(vars(args), device=DEV, gpu=torch.cuda.get_device_name(0) if DEV == "cuda" else "",
                    torch=torch.__version__, hip=getattr(torch.version, "hip", None) or "",
                    python=platform.python_version(), commit=git_commit(), command=" ".join(sys.argv),
                    started=time.strftime("%Y-%m-%d %H:%M:%S"), status="running")
    atomic_json(manifest, out / "manifest.json")
    log.info(f"=== {tag} {'(SMOKE) ' if args.smoke else ''}| {manifest['gpu'] or DEV} | torch {torch.__version__} "
             f"| commit {manifest['commit']} | seeds {args.seeds} | grelha {len(args.lambdas)}x{len(args.l2s)} em paralelo")

    kind = dsets.DATASETS[args.dataset]["kind"]
    test_domains = [None] if kind == "binary" else list(range(len(dsets.domainbed_domains(args.dataset))))
    gpath, dpath = out / "grid_val.csv", out / "diagnostics.csv"
    grid = pd.read_csv(gpath) if args.resume and gpath.exists() else pd.DataFrame()
    diag = pd.read_csv(dpath) if args.resume and dpath.exists() else pd.DataFrame()
    t_job = time.time()
    n_units, n_done = len(test_domains) * len(args.seeds), 0
    for td in test_domains:
        done = set()
        if len(grid):
            sel = grid if td is None else grid[grid["test_domain"].astype(str) == str(td)]
            done = set(sel["seed"].astype(int))
        todo = [s for s in args.seeds if s not in done]
        n_done += len(args.seeds) - len(todo)
        if not todo:
            log.info(f"domínio de teste {td}: já feito" if td is not None else "todas as seeds já feitas")
            continue
        if td is not None:
            log.info(f"--- domínio de teste {td} = {dsets.domainbed_domains(args.dataset)[td]}")
        try:
            refs, ref_l2 = references(args.dataset, args.noise, args.seeds, args, td)
        except Exception:
            log.error("ERM de referência falhou; salta este domínio:\n" + traceback.format_exc())
            continue
        mech = dict(seed=args.seeds[0]) if (td is None or td == 0) else None
        for seed in todo:
            t0 = time.time()
            try:
                rows, d = run_seed(args.dataset, args.noise, seed, refs[seed], ref_l2, args, td, out, mech)
                grid = pd.concat([grid, pd.DataFrame(rows)], ignore_index=True)
                diag = pd.concat([diag, pd.DataFrame(d)], ignore_index=True)
                atomic_csv(grid, gpath)
                atomic_csv(diag, dpath)
            except Exception:
                log.error(f"seed {seed} FALHOU (as outras continuam):\n" + traceback.format_exc())
            finally:
                if DEV == "cuda":
                    torch.cuda.empty_cache()
            n_done += 1
            el = time.time() - t_job
            log.info(f"[seed {seed}{'' if td is None else f' d{td}'}] {time.time() - t0:.0f}s | {n_done}/{n_units} "
                     f"| ETA do trabalho ~{el / max(n_done, 1) * (n_units - n_done) / 60:.0f} min | {gpu_mem()}")

    if not len(grid) or "val_metric" not in grid:
        log.error("nenhum resultado; nada a selecionar")
        manifest.update(status="failed", finished=time.strftime("%Y-%m-%d %H:%M:%S"))
        atomic_json(manifest, out / "manifest.json")
        sys.exit(1)
    grid = grid[grid["seed"].isin(args.seeds)]
    finals, chosen_all = [], {}
    for td in test_domains:
        g = grid if td is None else grid[grid["test_domain"].astype(str) == str(td)]
        chosen = select(g)
        chosen_all[str(td)] = chosen
        for method, c in chosen.items():
            f = g[(g["method"] == method) & (g["setting"] == c["setting"]) & (g["infer"].fillna("") == c["infer"])]
            finals.append(f)
            log.info(f"selecionado {'' if td is None else f'd{td} '}{method:10s} {c['infer']:18s} {c['setting']:20s} "
                     f"val {c['val_mean']:.3f}  teste {f['metric'].mean():.3f}  (n={c['n_seeds']})")
    atomic_json(chosen_all, out / "selected_hparams.json")
    atomic_csv(pd.concat(finals, ignore_index=True), out / "final.csv")
    manifest.update(status="done", finished=time.strftime("%Y-%m-%d %H:%M:%S"),
                    minutes=round((time.time() - t_job) / 60, 1))
    atomic_json(manifest, out / "manifest.json")
    try:
        from noise_study.mechanism import draw
        if (out / "mechanism.npz").exists():
            draw(out / "mechanism.npz", out / "mechanism.png")
            log.info(f"figura do mecanismo: {out / 'mechanism.png'}")
    except Exception:
        log.warning("figura do mecanismo falhou (os resultados ficam):\n" + traceback.format_exc())
    log.info(f"=== {tag} acabou em {(time.time() - t_job) / 60:.1f} min -> {out}")


if __name__ == "__main__":
    main()
