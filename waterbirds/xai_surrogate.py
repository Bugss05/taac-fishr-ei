"""XAI post-hoc, árvore substituta global (Waterbirds).

Para cada divisão e seed, ajusta uma árvore de decisão de profundidade 2 sobre os dois atributos
(fundo, tipo de pássaro) a PREVER A SAÍDA DO CLASSIFICADOR no teste (não a etiqueta verdadeira).
Reporta:
    fidelity  fração de exemplos em que a árvore reproduz a saída do classificador
    root      variável na raiz: 'fundo' (atalho) ou 'passaro' (sinal). Se o fundo está na raiz o
              classificador depende sobretudo do atalho.
Só olha para as predições guardadas por run_grid.py (data/waterbirds/preds_seed*.npz) para as
configurações escolhidas na validação (waterbirds/selected_hparams.json). Não treina nada.

    python waterbirds/xai_surrogate.py   ->   results/xai/waterbirds_surrogate.csv
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

REF_DIR = ROOT / "data" / "waterbirds"
FEATS = ROOT / "data" / "waterbirds_feats"
OUT = ROOT / "results" / "xai" / "waterbirds_surrogate.csv"
SEL_JSON = Path(__file__).resolve().parent / "selected_hparams.json"
NAMES = ["fundo", "passaro"]


def surrogate(pred, place, y):
    """Árvore de profundidade 2 sobre (fundo, tipo de pássaro). Devolve (fidelidade, raiz)."""
    X = np.stack([place, y], axis=1)
    tree = DecisionTreeClassifier(max_depth=2, random_state=0).fit(X, pred)
    fid = float((tree.predict(X) == pred).mean())
    if tree.tree_.node_count == 1:       # classificador constante: não há raiz
        return fid, "nenhuma"
    return fid, NAMES[int(tree.tree_.feature[0])]


def pred_key(method, c, seed):
    if method == "erm":
        return f"erm|{seed}"
    if method == "erm_control":
        return f"erm_control|{c['setting']}|{seed}"
    return f"{method}|{c['infer']}|{c['setting']}|{seed}"


def main():
    chosen = json.loads(SEL_JSON.read_text(encoding="utf-8"))
    g = np.load(FEATS / "test_g.npy")
    y, place = g // 2, g % 2
    rows = []
    for f in sorted(REF_DIR.glob("preds_seed*.npz")):
        seed = int(f.stem.replace("preds_seed", ""))
        P = np.load(f)
        for method, c in chosen.items():
            key = pred_key(method, c, seed)
            if key not in P.files:        # seed falhada para este método: fica de fora
                continue
            fid, root = surrogate(P[key].astype(int), place, y)
            rows.append(dict(dataset="waterbirds", method=method, seed=seed, fidelity=fid, root=root,
                             frac_pred_bird1=float(P[key].mean())))
    df = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(df.groupby("method").agg(fidelity=("fidelity", "mean"),
                                   root_fundo=("root", lambda r: (r == "fundo").mean()),
                                   n=("seed", "count")).round(3))
    print("escrito:", OUT)


if __name__ == "__main__":
    main()
