"""Varrimento paralelo do diagnóstico do Fishr-EI, com registo completo em CSV.

Para cada (ruído, seed) num processo próprio:
  1. cria a referência ERM se faltar (data/cmnist/ref_{ruído}_{seed}.npz);
  2. calcula as divisões pedidas e a sua composição (etiquetas trocadas, quanto a
     forma acerta em cada grupo, pureza);
  3. treina o Fishr (hiperparâmetros do artigo) em cada divisão.

Cada linha do CSV é um treino e leva tudo o que é preciso para o repetir e para
saber que não foi feito por engano: seed, ruído, divisão, hiperparâmetros,
hash do ficheiro de referência, commit do git (e se havia alterações por guardar),
versões, dispositivo, máquina, comando e hora. Um run_id comum identifica a
execução do script; um row_id identifica cada linha.

Retoma: linhas (ruído, seed, divisão) já no CSV são saltadas, salvo --overwrite.

Exemplos (na raiz do repo):
  python cmnist/diag_sweep.py --noises 0.05 --seeds 0 1 2 3 4 5 6 7 8 9 --train fishr_ei eiil
  python cmnist/diag_sweep.py --noises 0.05 0.25 --seeds 0 1 2 --workers 3
  python cmnist/diag_sweep.py --steps 20 --ref-steps 20 --out results/cmnist/smoke.csv   # teste rápido
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import platform
import socket
import subprocess
import sys
import time
import uuid
from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPLITS = ("true", "eiil", "fishr_ei", "ideal_cor")
COLLAPSE_TRAIN_ACC = 0.6

COLUMNS = [
    "row_id", "run_id", "timestamp_utc", "noise", "seed", "split",
    "train_acc", "test_acc", "collapsed",
    "group1_fraction", "purity_color", "label_flip_g1", "label_flip_g0",
    "shape_acc_g1", "shape_acc_g0", "shape_gap",
    "erm_ref_train_acc", "erm_ref_test_acc", "ref_file", "ref_sha256_12",
    "fishr_hp", "inference_hp", "train_seconds",
    "device", "gpu_name", "torch_version", "hip_version", "cuda_version",
    "python_version", "platform", "hostname",
    "git_commit", "git_dirty", "command",
]


def git_info():
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                         text=True, stderr=subprocess.DEVNULL).strip()
        dirty = subprocess.check_output(["git", "status", "--porcelain", "--", "cmnist", "shared"],
                                        cwd=ROOT, text=True, stderr=subprocess.DEVNULL).strip()
        return commit, int(bool(dirty))
    except Exception:
        return "desconhecido", -1


def sha256_12(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def composition(split, ref, fit):
    import numpy as np
    cdis = 1 - ref["group"].astype(int)                 # 1 = cor discorda da etiqueta
    flip = (ref["y"] != ref["digit_lt5"]).astype(int)    # 1 = etiqueta trocada
    shape_ok = (ref["digit_lt5"] == ref["y"]).astype(float)
    s, c, f, sh = split[fit], cdis[fit], flip[fit], shape_ok[fit]
    if c[s == 1].mean() < c[s == 0].mean():              # g1 = grupo com mais cor discordante
        s = 1 - s
    agree = float((s == c).mean())
    return {
        "group1_fraction": float(s.mean()),
        "purity_color": max(agree, 1 - agree),
        "label_flip_g1": float(f[s == 1].mean()), "label_flip_g0": float(f[s == 0].mean()),
        "shape_acc_g1": float(sh[s == 1].mean()), "shape_acc_g0": float(sh[s == 0].mean()),
        "shape_gap": float(abs(sh[s == 1].mean() - sh[s == 0].mean())),
    }


def run_cell(noise, seed, todo, steps, ref_steps, mnist_root, threads):
    """Corre num processo próprio. Devolve uma lista de dicionários (uma linha por divisão)."""
    sys.path.insert(0, str(ROOT / "cmnist"))
    sys.path.insert(0, str(ROOT))
    import numpy as np
    import torch
    if threads:
        torch.set_num_threads(threads)
    from common import FISHR_HP, get_device, make_data, ref_path, train_fishr
    from grid_io import load_ref
    from reference import build_reference
    import splits

    device = get_device()
    path = ref_path(noise, seed)
    if not path.exists():
        build_reference(noise, seed, device, mnist_root, steps=ref_steps)
    ref = load_ref(noise, seed)
    fit = ~ref["is_val"].astype(bool)
    inf_hp = {"fishr_ei": {"n_steps": 100, "lr": 0.0}}
    divs = {}
    for name in todo:
        if name == "ideal_cor":
            divs[name] = 1 - ref["group"].astype(int)
        else:
            divs[name] = splits.make_split(name, ref, seed, inf_hp).astype(int)

    data = make_data(noise, seed, mnist_root, device)
    tr, te = data["train"], data["test"]
    fitt = torch.as_tensor(fit, device=device)
    hp_override = {"steps": steps} if steps else None
    fishr_hp = dict(FISHR_HP, **(hp_override or {}))
    gpu = torch.cuda.get_device_name(0) if torch.cuda.is_available() else ""
    common = {
        "noise": noise, "seed": seed,
        "erm_ref_train_acc": float(ref["train_acc"]), "erm_ref_test_acc": float(ref["test_acc"]),
        "ref_file": str(path.relative_to(ROOT)), "ref_sha256_12": sha256_12(path),
        "fishr_hp": json.dumps(fishr_hp, sort_keys=True),
        "device": str(device), "gpu_name": gpu, "torch_version": torch.__version__,
        "hip_version": getattr(torch.version, "hip", None) or "",
        "cuda_version": getattr(torch.version, "cuda", None) or "",
    }
    rows = []
    for name, s in divs.items():
        t0 = time.time()
        env = torch.as_tensor(s, dtype=torch.float32, device=device)
        _, m = train_fishr(tr["x"][fitt], tr["y"][fitt], env[fitt], te["x"], te["y"],
                           seed=seed, hp=hp_override)
        row = dict(common, split=name, train_acc=m["train_acc"], test_acc=m["test_acc"],
                   collapsed=int(m["train_acc"] < COLLAPSE_TRAIN_ACC),
                   train_seconds=round(time.time() - t0, 1),
                   inference_hp=json.dumps(inf_hp.get(name, {}) if name != "eiil"
                                           else getattr(splits, "EIIL_DEFAULT", {}), sort_keys=True))
        row.update(composition(s, ref, fit))
        rows.append(row)
    return rows


def read_done(path):
    if not path.exists():
        return set()
    with open(path, newline="", encoding="utf-8") as fh:
        return {(float(r["noise"]), int(r["seed"]), r["split"]) for r in csv.DictReader(fh)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--noises", type=float, nargs="+", default=[0.05, 0.25])
    ap.add_argument("--seeds", type=int, nargs="+", default=list(range(10)))
    ap.add_argument("--train", nargs="+", default=list(SPLITS), choices=list(SPLITS))
    ap.add_argument("--workers", type=int, default=2,
                    help="processos em paralelo (um por ruído x seed); cada um ocupa ~3-4 GB de GPU")
    ap.add_argument("--threads", type=int, default=0, help="threads do torch por processo (0 = automático)")
    ap.add_argument("--out", default="results/cmnist/diag_sweep.csv")
    ap.add_argument("--mnist-root", default=None)
    ap.add_argument("--steps", type=int, default=None, help="só para testes rápidos")
    ap.add_argument("--ref-steps", type=int, default=None, help="só para testes rápidos")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set() if args.overwrite else read_done(out)
    jobs = []
    for noise in args.noises:
        for seed in args.seeds:
            todo = [s for s in args.train if (noise, seed, s) not in done]
            if todo:
                jobs.append((noise, seed, todo))
    commit, dirty = git_info()
    run_id = uuid.uuid4().hex[:8]
    meta = {
        "run_id": run_id, "python_version": platform.python_version(),
        "platform": platform.platform(), "hostname": socket.gethostname(),
        "git_commit": commit, "git_dirty": dirty, "command": " ".join([Path(sys.executable).name] + sys.argv),
    }
    print("run_id %s | commit %s%s | %d células (ruído x seed) | %d processos | saída %s" % (
        run_id, commit[:8], " (com alterações por guardar)" if dirty == 1 else "", len(jobs),
        args.workers, out), flush=True)
    if dirty == 1:
        print("AVISO: há alterações por guardar em cmnist/ ou shared/; o commit não descreve o código exato.")
    if args.steps or args.ref_steps:
        print("AVISO: passos reduzidos (--steps/--ref-steps): resultados só para teste.")
    if not jobs:
        print("Nada a fazer (tudo já está no CSV; usar --overwrite para refazer).")
        return

    new_file = not out.exists() or args.overwrite
    mode = "w" if args.overwrite else "a"
    t_start = time.time()
    with open(out, mode, newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        if new_file:
            writer.writeheader()

        def record(rows, k, total, n, s):
            stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            for r in rows:
                r.update(meta, row_id=uuid.uuid4().hex[:12], timestamp_utc=stamp)
                writer.writerow({c: r.get(c, "") for c in COLUMNS})
            fh.flush()
            print("[%d/%d] ruído %.2f seed %d: %s" % (k, total, n, s, "  ".join(
                "%s teste %.3f%s" % (r["split"], r["test_acc"], " (colapso)" if r["collapsed"] else "")
                for r in rows)), flush=True)

        pending = list(jobs)
        workers = args.workers
        k = 0
        while pending:
            retry = []
            with ProcessPoolExecutor(max_workers=workers) as pool:
                futures = {pool.submit(run_cell, n, s, todo, args.steps, args.ref_steps,
                                       args.mnist_root, args.threads): (n, s, todo)
                           for n, s, todo in pending}
                for fut in as_completed(futures):
                    n, s, todo = futures[fut]
                    try:
                        rows = fut.result()
                    except BrokenProcessPool:
                        retry.append((n, s, todo))   # um processo morreu (ex.: memória da GPU)
                        continue
                    except Exception as exc:          # erro real nesta célula: não repetir
                        k += 1
                        print("[%d/%d] ruído %.2f seed %d FALHOU: %r" % (k, len(jobs), n, s, exc),
                              flush=True)
                        continue
                    k += 1
                    record(rows, k, len(jobs), n, s)
            if retry and workers == 1:
                for n, s, _ in retry:
                    k += 1
                    print("[%d/%d] ruído %.2f seed %d FALHOU mesmo com 1 processo" % (k, len(jobs), n, s))
                break
            if retry:
                workers = max(1, workers // 2)
                print("AVISO: um processo morreu (provavelmente memória da GPU). A repetir %d células "
                      "com %d processo(s)." % (len(retry), workers), flush=True)
            pending = retry
    print("feito em %.0fs -> %s" % (time.time() - t_start, out))


if __name__ == "__main__":
    main()
