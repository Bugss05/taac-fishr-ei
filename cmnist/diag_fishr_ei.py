"""Diagnóstico: porque é que o Fishr treinado na divisão fishr_ei colapsa (~0.50)?

Para cada ruído (1 seed), compara as divisões true, eiil, fishr_ei e a divisão
"ideal" (cor concorda / discorda da etiqueta) em duas coisas:

  1. Composição: em cada grupo, fração de etiquetas trocadas e quanto a FORMA
     acerta a etiqueta. Se a forma acerta muito menos num grupo do que no outro,
     nem o preditor invariante satisfaz a penalização do Fishr nessa divisão.
  2. Treino do Fishr (hiperparâmetros do artigo) em cada divisão: exatidão de
     treino e teste no fim.

Corre na GPU se houver. Cria a referência ERM se faltar.
Uso (na raiz do repo, branch com cmnist/ e shared/fishr_ei.py):
  python cmnist/diag_fishr_ei.py --noises 0.05 0.25 --seed 0
"""
import argparse
import json
import time

import numpy as np
import torch

from common import get_device, make_data, ref_path, train_fishr
from grid_io import load_ref
from reference import build_reference
import splits


def composition(split, ref, fit):
    cdis = 1 - ref["group"].astype(int)                 # 1 = cor discorda
    flip = (ref["y"] != ref["digit_lt5"]).astype(int)    # 1 = etiqueta trocada
    shape_ok = (ref["digit_lt5"] == ref["y"]).astype(float)
    s, c, f, sh = split[fit], cdis[fit], flip[fit], shape_ok[fit]
    if c[s == 1].mean() < c[s == 0].mean():              # g1 = grupo com mais cor discordante
        s = 1 - s
    purity = max((s == c).mean(), 1 - (s == c).mean())
    return {
        "tamanho_g1": float(s.mean()),
        "pureza_cor": float(purity),
        "troca_etiqueta_g1": float(f[s == 1].mean()),
        "troca_etiqueta_g0": float(f[s == 0].mean()),
        "forma_acerta_g1": float(sh[s == 1].mean()),
        "forma_acerta_g0": float(sh[s == 0].mean()),
        "gap_forma": float(abs(sh[s == 1].mean() - sh[s == 0].mean())),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--noises", type=float, nargs="+", default=[0.05, 0.25])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--mnist-root", default=None)
    ap.add_argument("--no-train", action="store_true", help="só a composição (segundos)")
    ap.add_argument("--train", nargs="+", default=["true", "eiil", "fishr_ei", "ideal_cor"],
                    help="divisões a treinar (a composição mostra sempre todas)")
    args = ap.parse_args()
    device = get_device()
    print("device:", device, flush=True)
    out = {}
    for noise in args.noises:
        if not ref_path(noise, args.seed).exists():
            build_reference(noise, args.seed, device, args.mnist_root)
        ref = load_ref(noise, args.seed)
        fit = ~ref["is_val"].astype(bool)
        divs = {name: splits.make_split(name, ref, args.seed,
                                        {"fishr_ei": {"n_steps": 100, "lr": 0.0}}).astype(int)
                for name in ("true", "eiil", "fishr_ei")}
        divs["ideal_cor"] = 1 - ref["group"].astype(int)
        print("\n== ruído %.2f  (ERM de referência: teste %.3f)" % (noise, float(ref["test_acc"])))
        print("%-10s %7s %7s %9s %9s %8s %8s %6s" % ("divisão", "tam_g1", "pureza", "troca_g1",
              "troca_g0", "forma_g1", "forma_g0", "gap"))
        res = {}
        for name, s in divs.items():
            c = composition(s, ref, fit)
            res[name] = c
            print("%-10s %7.3f %7.3f %9.2f %9.2f %8.2f %8.2f %6.2f" % (
                name, c["tamanho_g1"], c["pureza_cor"], c["troca_etiqueta_g1"],
                c["troca_etiqueta_g0"], c["forma_acerta_g1"], c["forma_acerta_g0"], c["gap_forma"]),
                flush=True)
        if not args.no_train:
            data = make_data(noise, args.seed, args.mnist_root, device)
            tr, te = data["train"], data["test"]
            fitt = torch.as_tensor(fit, device=device)
            print("%-10s %8s %8s %6s" % ("divisão", "treino", "teste", "seg"))
            for name, s in divs.items():
                if name not in args.train:
                    continue
                t0 = time.time()
                env = torch.as_tensor(s, dtype=torch.float32, device=device)
                _, m = train_fishr(tr["x"][fitt], tr["y"][fitt], env[fitt], te["x"], te["y"],
                                   seed=args.seed)
                res[name].update({"treino": m["train_acc"], "teste": m["test_acc"]})
                print("%-10s %8.3f %8.3f %6.0f" % (name, m["train_acc"], m["test_acc"],
                                                  time.time() - t0), flush=True)
        out["%.2f" % noise] = res
    with open("results/cmnist/diag_fishr_ei.json", "w") as fh:
        json.dump(out, fh, indent=1)
    print("\nguardado em results/cmnist/diag_fishr_ei.json")


if __name__ == "__main__":
    main()
