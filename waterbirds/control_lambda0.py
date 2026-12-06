"""Controlo λ=0: o ganho do Fishr vem da penalização ou da amostragem por ambiente?

O Fishr sorteia `bs` exemplos de CADA ambiente por passo. Numa divisão com um grupo pequeno e
difícil (erros do ERM, EIIL, Fishr-EI) isso sobreamostra esses exemplos, como o JTT, sem
penalização nenhuma. Este controlo treina exatamente o mesmo (mesmas divisões, mesma amostragem,
calendário, reinício do otimizador, lr, passos) com a penalização DESLIGADA em todos os passos.

    penalização = (Fishr, λ escolhido na validação)  vs  sem penalização (λ=0)

l2 do controlo escolhido na VALIDAÇÃO (maior worst-group médio nas seeds), como no resto. As
divisões são as de run_grid.py, com os passos/lr do EIIL escolhidos em selected_hparams.json.
Escreve results/controls/waterbirds_lambda0.csv (fora de results/raw/: formato próprio).

    python waterbirds/control_lambda0.py            # 10 seeds
    python waterbirds/control_lambda0.py --seeds 0 1
"""
import argparse
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from shared.seeds import SEEDS_WATERBIRDS  # noqa: E402
from waterbirds.common import DEV, REF_DIR, load_all, train_one  # noqa: E402
from waterbirds.run_grid import SEL_JSON, evaluate, inferred_splits  # noqa: E402

OUT = ROOT / "results" / "controls" / "waterbirds_lambda0.csv"
SPLITS = ["true", "random", "erm_errors", "eiil", "fishr_ei"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=SEEDS_WATERBIRDS)
    ap.add_argument("--l2s", type=float, nargs="+", default=[1e-3, 1e-2, 1e-1])
    ap.add_argument("--steps", type=int, default=1000)
    ap.add_argument("--anneal", type=int, default=300)
    ap.add_argument("--bs", type=int, default=256)
    ap.add_argument("--lr", type=float, default=1e-3)
    args = ap.parse_args()

    chosen = json.loads(SEL_JSON.read_text(encoding="utf-8"))
    eiil = chosen["eiil"]["infer"]                       # "steps=10000,lr=0.001"
    steps, lr = (float(v.split("=")[1]) for v in eiil.split(","))
    cand = [(int(steps), float(lr))]
    D = load_all()
    rows = []
    for seed in args.seeds:
        t0 = time.time()
        ref = np.load(REF_DIR / f"ref_{seed}.npz")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            splits = inferred_splits(ref, seed, D, cand)
        for key, (split, infer, _) in splits.items():
            method = key.split("|")[0]
            if method not in SPLITS or not (0 < split.sum() < len(split)):
                continue
            env = torch.tensor(split.astype(np.int64), device=DEV)
            for l2 in args.l2s:
                w, b = train_one(D["Xtr"], D["Ytr"], env, "fishr", 0.0, l2, seed, args.steps,
                                 args.anneal, args.bs, args.lr, use_penalty=False)
                m, _ = evaluate(D, w, b)
                rows.append(dict(dataset="waterbirds", method=method, setting=f"lambda=0,l2={l2:g}",
                                 seed=seed, **m))
        print(f"[seed {seed}] feita em {time.time() - t0:.0f}s", flush=True)
        OUT.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(OUT, index=False)
    print("escrito:", OUT)


if __name__ == "__main__":
    main()
