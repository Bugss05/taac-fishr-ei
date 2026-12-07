"""Verifica o ambiente e os dados antes de deixar a noite a correr.

    python noise_study/check_data.py
Sai com código 1 se faltar alguma coisa essencial.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ok = True
try:
    import torch
    print("torch", torch.__version__, "| hip", getattr(torch.version, "hip", None))
    if torch.cuda.is_available():
        print("GPU:", torch.cuda.get_device_name(0))
        x = torch.randn(4096, 2048, device="cuda"); (x @ x.T).sum().item()
        print("teste na GPU: ok")
    else:
        print("ERRO: torch.cuda.is_available() = False (o PyTorch não vê a GPU)"); ok = False
except Exception as e:
    print("ERRO a importar/usar o torch:", e); ok = False

for mod in ("numpy", "pandas", "scipy", "matplotlib"):
    try:
        __import__(mod)
    except Exception as e:
        print(f"ERRO: falta {mod}: {e}"); ok = False

from noise_study.data import DATASETS, FEATS, check  # noqa: E402
for ds in DATASETS:
    if not (FEATS[ds] / "test_g.npy").exists():
        print(f"AVISO: {ds}: sem features em {FEATS[ds]} (correr setup_datasets.bat)")
        continue
    try:
        info = check(ds)
        print(ds, {k: (v["n"], v["dim"], v["groups"]) for k, v in info.items()})
    except Exception as e:
        print(f"ERRO: {ds}: {e}"); ok = False

if not (FEATS["waterbirds"] / "test_g.npy").exists():
    ok = False
print("TUDO OK" if ok else "HÁ PROBLEMAS (ver acima)")
sys.exit(0 if ok else 1)
