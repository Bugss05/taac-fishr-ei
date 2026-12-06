"""ERM de referência do Colored MNIST, um por (ruído, seed).

Treina o MLP com ERM (mesmos hiperparâmetros e calendário do Fishr, sem
penalização; é o modelo de referência do EIIL) nos 90% de treino dos dois
ambientes verdadeiros, e guarda em data/cmnist/ref_{ruído}_{seed}.npz, para
TODOS os exemplos de treino (incluindo os de validação):

  grads     (n, 391) float32  gradiente da BCE por exemplo na última camada,
                              (p - y) * [z, 1], o mesmo que o Fishr usa
  logits    (n,)     float32  logits do ERM (o EIIL precisa deles)
  pred      (n,)     int8     predição do ERM (logit > 0)
  y         (n,)     int8     etiqueta final (com ruído)
  true_env  (n,)     int8     ambiente do benchmark (0: cor 0.2, 1: cor 0.1)
  group     (n,)     int8     1 se a cor concorda com a etiqueta, 0 se não
  is_val    (n,)     bool     exemplo da validação (10% de cada ambiente)
  color, digit_lt5 (n,) int8  para análise
  train_acc, val_acc, test_acc  exatidões do ERM de referência

Exemplo:
  python cmnist/reference.py                         # 3 ruídos x 10 seeds + seeds de seleção
  python cmnist/reference.py --noises 0.25 --seeds 0 1
"""
import argparse
import time

import numpy as np
import torch

from common import (DATA_DIR, GRID_SEEDS, NOISES, SELECTION_SEEDS, accuracy,
                    get_device, make_data, per_example_last_layer_grads,
                    predict, ref_path, train_fishr)


def build_reference(noise, seed, device, mnist_root=None, steps=None, overwrite=False):
    path = ref_path(noise, seed)
    if path.exists() and not overwrite:
        print("já existe:", path, flush=True)
        return path
    start = time.time()
    data = make_data(noise, seed, mnist_root, device)
    train, test = data["train"], data["test"]
    fit = ~train["is_val"]
    hp = {"steps": steps} if steps else None
    model, _ = train_fishr(train["x"][fit], train["y"][fit], train["true_env"][fit],
                           test["x"], test["y"], seed=seed, hp=hp, use_penalty=False)
    feats, logits = predict(model, train["x"])
    grads = per_example_last_layer_grads(feats, logits, train["y"])
    _, test_logits = predict(model, test["x"])

    def i8(t):
        return t.detach().cpu().numpy().astype(np.int8)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        grads=grads.detach().cpu().numpy().astype(np.float32),
        logits=logits.detach().cpu().numpy().astype(np.float32),
        pred=i8(logits > 0),
        y=i8(train["y"]),
        true_env=i8(train["true_env"]),
        group=i8(train["group"]),
        is_val=train["is_val"].cpu().numpy(),
        color=i8(train["color"]),
        digit_lt5=i8(train["digit_lt5"]),
        train_acc=accuracy(logits[fit], train["y"][fit]),
        val_acc=accuracy(logits[~fit], train["y"][~fit]),
        test_acc=accuracy(test_logits, test["y"]),
        noise=noise,
        seed=seed,
    )
    print("ref ruído=%.2f seed=%d  treino %.3f  teste %.3f  (%.0fs) -> %s" % (
        noise, seed, accuracy(logits[fit], train["y"][fit]),
        accuracy(test_logits, test["y"]), time.time() - start, path), flush=True)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--noises", type=float, nargs="+", default=list(NOISES))
    parser.add_argument("--seeds", type=int, nargs="+",
                        default=list(GRID_SEEDS) + list(SELECTION_SEEDS))
    parser.add_argument("--mnist-root", default=None)
    parser.add_argument("--steps", type=int, default=None, help="só para testes rápidos")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    device = get_device()
    print("device:", device, flush=True)
    for noise in args.noises:
        for seed in args.seeds:
            build_reference(noise, seed, device, args.mnist_root, args.steps, args.overwrite)


if __name__ == "__main__":
    torch.set_num_threads(max(1, torch.get_num_threads()))
    main()
