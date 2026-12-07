"""Descarrega (via wilds) e extrai features ResNet-50 do CelebA (ou do Waterbirds) com o
mesmo pré-processamento de waterbirds/extract_features.py: Resize(256) -> CenterCrop(224) ->
normalização ImageNet, ResNet-50 ImageNet1K_V1 sem a camada final (2048-d).

Saída em data/<dataset>_feats/{train,val,test}_{x,y,a,g}.npy, com g = 2*y + a e
    celebA     : y = Blond_Hair, a = 1 - Male   (o atalho: mulheres loiras, homens não loiros)
    waterbirds : y = pássaro aquático, a = fundo de água (igual a waterbirds/extract_features.py)

    python noise_study/extract_features.py --dataset celebA
    python noise_study/extract_features.py --dataset celebA --download-only
"""
import argparse
import time
from pathlib import Path

import numpy as np
import torch
import torchvision.transforms as T
from torch.utils.data import DataLoader
from torchvision.models import ResNet50_Weights, resnet50

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def get_ds(name, download):
    from wilds import get_dataset
    return get_dataset(dataset=name, root_dir=str(DATA), download=download)


def spurious_attr(ds, name):
    """Atributo espúrio a (0/1) por exemplo, codificado para a == y ser 'o atalho concorda'."""
    fields = [f.lower() for f in ds.metadata_fields]
    meta = ds.metadata_array
    if name == "celebA":
        return 1 - meta[:, fields.index("male")].numpy().astype(np.int64)
    if name == "waterbirds":
        return meta[:, fields.index("background")].numpy().astype(np.int64)
    raise ValueError(name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="celebA", choices=["celebA", "waterbirds"])
    ap.add_argument("--batch_size", type=int, default=256)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--download-only", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    ds = get_ds(args.dataset, download=True)
    print("dados em:", ds.data_dir, f"({time.time() - t0:.0f}s)", flush=True)
    if args.download_only:
        return

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    print("device:", dev, torch.cuda.get_device_name(0) if dev == "cuda" else "", flush=True)
    model = resnet50(weights=ResNet50_Weights.IMAGENET1K_V1)
    model.fc = torch.nn.Identity()
    model.eval().to(dev)
    tf = T.Compose([T.Resize(256), T.CenterCrop(224), T.ToTensor(),
                    T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])

    a_all = spurious_attr(ds, args.dataset)
    y_all = ds.y_array.numpy().astype(np.int64)
    out = DATA / f"{args.dataset}_feats"
    out.mkdir(parents=True, exist_ok=True)
    for split in ("train", "val", "test"):
        if (out / f"{split}_g.npy").exists():
            print(split, "já existe, a saltar", flush=True)
            continue
        sub = ds.get_subset(split, transform=tf)
        idx = np.asarray(sub.indices)
        dl = DataLoader(sub, batch_size=args.batch_size, num_workers=args.workers,
                        shuffle=False, pin_memory=(dev == "cuda"), persistent_workers=False)
        feats, t1 = [], time.time()
        with torch.no_grad(), torch.autocast(dev, enabled=(dev == "cuda")):
            for k, (xb, yb, _) in enumerate(dl):
                feats.append(model(xb.to(dev, non_blocking=True)).float().cpu().numpy())
                if k % 50 == 0:
                    done = (k + 1) * args.batch_size
                    rate = done / max(time.time() - t1, 1e-9)
                    print(f"{split}: {min(done, len(idx))}/{len(idx)}  ({rate:.0f} img/s)", flush=True)
        x = np.concatenate(feats).astype(np.float32)
        y, a = y_all[idx], a_all[idx]
        g = 2 * y + a
        assert len(x) == len(y), "número de features diferente do número de exemplos"
        for nm, arr in (("x", x), ("y", y), ("a", a), ("g", g)):
            np.save(out / f"{split}_{nm}.npy", arr)        # g por último: marca o split como feito
        print(split, "grupos [y0a0, y0a1, y1a0, y1a1]:", np.bincount(g, minlength=4).tolist(),
              f"({time.time() - t1:.0f}s)", flush=True)
    print(f"feito em {time.time() - t0:.0f}s ->", out)


if __name__ == "__main__":
    main()
