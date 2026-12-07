"""Descarrega os datasets e extrai as features fixas (o único passo pesado de dados).

    python noise_study/prepare.py                         # todos
    python noise_study/prepare.py --datasets celebA PACS  # só alguns
    python noise_study/prepare.py --download-only

Datasets e origem:
  waterbirds     wilds (≈1 GB)      ResNet-50 ImageNet, 2048-d   (salta se já houver data/waterbirds_feats)
  celebA         wilds (≈1.3 GB)    ResNet-50                    y = loiro, a = não homem
  civilcomments  wilds (≈90 MB)     DistilBERT (média dos tokens), 768-d   y = tóxico, a = menciona identidade
  PACS, VLCS     Google Drive (ids do script oficial do DomainBed), ResNet-50, 4 domínios cada
Pré-processamento das imagens igual ao da grelha principal: Resize(256) -> CenterCrop(224) ->
normalização ImageNet. Cada dataset em try/except: se um falhar, os outros continuam.
Retoma: um dataset com features completas é saltado; um split já gravado também.
"""
import argparse
import json
import logging
import shutil
import sys
import tarfile
import time
import traceback
import zipfile
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from noise_study.datasets import DATA_ROOT  # noqa: E402  (TAAC_DATA, ex.: D:\taac_data)
DATA = DATA_ROOT
FEATS = DATA / "feats"
DOMAINBED = DATA / "domainbed"
GDRIVE = {"PACS": "1JFr8f805nMUelQWWmfnJR3y4_SYoN5Pd", "VLCS": "1skwblH1_okBwxWxmRsp9_qi15hyPpxg8"}
log = logging.getLogger("prepare")
DEV = "cuda" if torch.cuda.is_available() else "cpu"


def setup_logging():
    (ROOT / "logs").mkdir(exist_ok=True)
    log.setLevel(logging.DEBUG)
    fmt = logging.Formatter("%(asctime)s %(levelname)-5s %(message)s", "%Y-%m-%d %H:%M:%S")
    for h in (logging.FileHandler(ROOT / "logs" / "prepare.log", encoding="utf-8"), logging.StreamHandler(sys.stdout)):
        h.setFormatter(fmt)
        log.addHandler(h)


def resnet():
    from torchvision.models import ResNet50_Weights, resnet50
    import torchvision.transforms as T
    m = resnet50(weights=ResNet50_Weights.IMAGENET1K_V1)
    m.fc = torch.nn.Identity()
    tf = T.Compose([T.Resize(256), T.CenterCrop(224), T.ToTensor(),
                    T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])
    return m.eval().to(DEV), tf


@torch.no_grad()
def run_loader(model, loader, n, label):
    feats, t0 = [], time.time()
    with torch.autocast(DEV, enabled=(DEV == "cuda")):
        for k, batch in enumerate(loader):
            xb = batch[0]
            feats.append(model(xb.to(DEV, non_blocking=True)).float().cpu().numpy())
            if k % 25 == 0:
                done = sum(len(f) for f in feats)
                log.info(f"    {label}: {done}/{n}  ({done / max(time.time() - t0, 1e-9):.0f}/s)")
    return np.concatenate(feats).astype(np.float32)


# ----------------------------------------------------------------------------- wilds (imagens)
def wilds_images(name, args):
    from torch.utils.data import DataLoader
    from wilds import get_dataset
    out = FEATS / name
    if all((out / f"{s}_a.npy").exists() for s in ("train", "val", "test")):
        log.info(f"{name}: features já existem em {out}")
        return
    log.info(f"{name}: download (wilds) para {DATA} ...")
    ds = get_dataset(dataset=name, root_dir=str(DATA), download=True)
    if args.download_only:
        return
    fields = [f.lower() for f in ds.metadata_fields]
    meta = ds.metadata_array
    if name == "celebA":
        a_all = 1 - meta[:, fields.index("male")].numpy().astype(np.int64)
    else:  # waterbirds
        a_all = meta[:, fields.index("background")].numpy().astype(np.int64)
    y_all = ds.y_array.numpy().astype(np.int64)
    model, tf = resnet()
    out.mkdir(parents=True, exist_ok=True)
    for split in ("train", "val", "test"):
        if (out / f"{split}_a.npy").exists():
            continue
        sub = ds.get_subset(split, transform=tf)
        idx = np.asarray(sub.indices)
        dl = DataLoader(sub, batch_size=args.batch_size, num_workers=args.workers, shuffle=False, pin_memory=(DEV == "cuda"))
        x = run_loader(model, dl, len(idx), f"{name}/{split}")
        np.save(out / f"{split}_x.npy", x)
        np.save(out / f"{split}_y.npy", y_all[idx])
        np.save(out / f"{split}_a.npy", a_all[idx])       # último: marca o split como completo
        g = 2 * y_all[idx] + a_all[idx]
        log.info(f"  {name}/{split}: {len(idx)} exemplos, grupos [y0a0,y0a1,y1a0,y1a1] = {np.bincount(g, minlength=4).tolist()}")


# ----------------------------------------------------------------------------- wilds (texto)
def civilcomments(args):
    from wilds import get_dataset
    out = FEATS / "civilcomments"
    if all((out / f"{s}_a.npy").exists() for s in ("train", "val", "test")):
        log.info(f"civilcomments: features já existem em {out}")
        return
    log.info("civilcomments: download (wilds) ...")
    ds = get_dataset(dataset="civilcomments", root_dir=str(DATA), download=True)
    if args.download_only:
        return
    from transformers import AutoModel, AutoTokenizer
    name = "distilbert-base-uncased"
    log.info(f"  modelo de texto: {name} (descarregado do Hugging Face na primeira vez)")
    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModel.from_pretrained(name).eval().to(DEV)
    texts = getattr(ds, "_text_array", None)
    if texts is None:
        texts = [ds.get_input(i) for i in range(len(ds))]
    fields = [f.lower() for f in ds.metadata_fields]
    a_all = ds.metadata_array[:, fields.index("identity_any")].numpy().astype(np.int64)
    y_all = ds.y_array.numpy().astype(np.int64)
    split_arr = np.asarray(ds.split_array)
    out.mkdir(parents=True, exist_ok=True)
    for split in ("train", "val", "test"):
        if (out / f"{split}_a.npy").exists():
            continue
        idx = np.where(split_arr == ds.split_dict[split])[0]
        feats, t0, bs = [], time.time(), args.text_batch
        with torch.no_grad(), torch.autocast(DEV, enabled=(DEV == "cuda")):
            for s in range(0, len(idx), bs):
                batch = [str(texts[i]) for i in idx[s:s + bs]]
                enc = tok(batch, padding=True, truncation=True, max_length=128, return_tensors="pt").to(DEV)
                h = model(**enc).last_hidden_state
                m = enc["attention_mask"].unsqueeze(-1).to(h.dtype)
                feats.append(((h * m).sum(1) / m.sum(1).clamp_min(1)).float().cpu().numpy())
                if (s // bs) % 50 == 0:
                    log.info(f"    civilcomments/{split}: {s + len(batch)}/{len(idx)}  ({(s + len(batch)) / max(time.time() - t0, 1e-9):.0f}/s)")
        np.save(out / f"{split}_x.npy", np.concatenate(feats).astype(np.float32))
        np.save(out / f"{split}_y.npy", y_all[idx])
        np.save(out / f"{split}_a.npy", a_all[idx])
        g = 2 * y_all[idx] + a_all[idx]
        log.info(f"  civilcomments/{split}: {len(idx)} exemplos, grupos = {np.bincount(g, minlength=4).tolist()}")


# ----------------------------------------------------------------------------- DomainBed
def _safe_extract(archive, dest):
    dest = Path(dest).resolve()
    if str(archive).endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            for m in z.namelist():
                if not (dest / m).resolve().is_relative_to(dest):
                    raise RuntimeError(f"caminho suspeito no zip: {m}")
            z.extractall(dest)
    else:
        with tarfile.open(archive) as t:
            try:
                t.extractall(dest, filter="data")
            except TypeError:
                for m in t.getmembers():
                    if not (dest / m.name).resolve().is_relative_to(dest) or m.issym() or m.islnk():
                        raise RuntimeError(f"entrada suspeita no tar: {m.name}")
                t.extractall(dest)


def domainbed_download(name):
    folder = DOMAINBED / name
    if folder.exists() and any(folder.iterdir()):
        log.info(f"{name}: imagens já em {folder}")
        return folder
    import gdown
    DOMAINBED.mkdir(parents=True, exist_ok=True)
    archive = DOMAINBED / (f"{name}.zip" if name == "PACS" else f"{name}.tar.gz")
    if not archive.exists() or archive.stat().st_size < 1_000_000:
        log.info(f"{name}: download do Google Drive (id {GDRIVE[name]}) ...")
        try:
            gdown.download(id=GDRIVE[name], output=str(archive), quiet=False)
        except Exception as e:
            raise RuntimeError(
                f"o Google Drive recusou o download automático ({type(e).__name__}). Descarrega no browser "
                f"https://drive.google.com/uc?id={GDRIVE[name]} e grava como {archive}; depois corre isto de novo.") from None
    log.info(f"{name}: a extrair {archive.name} ...")
    _safe_extract(archive, DOMAINBED)
    if name == "PACS" and (DOMAINBED / "kfold").exists():
        shutil.move(str(DOMAINBED / "kfold"), str(folder))
    if not folder.exists():
        raise RuntimeError(f"depois de extrair não encontrei {folder}")
    return folder


def domainbed(name, args):
    from torch.utils.data import DataLoader
    from torchvision.datasets import ImageFolder
    out = FEATS / name
    if (out / "d.npy").exists():
        log.info(f"{name}: features já existem em {out}")
        return
    folder = domainbed_download(name)
    if args.download_only:
        return
    domains = sorted(p.name for p in folder.iterdir() if p.is_dir())
    classes = sorted({c.name for dom in domains for c in (folder / dom).iterdir() if c.is_dir()})
    log.info(f"  {name}: domínios {domains}, {len(classes)} classes")
    model, tf = resnet()
    X, Y, Dm = [], [], []
    for di, dom in enumerate(domains):
        ds = ImageFolder(folder / dom, transform=tf)
        remap = np.array([classes.index(c) for c in ds.classes])
        dl = DataLoader(ds, batch_size=args.batch_size, num_workers=args.workers, shuffle=False, pin_memory=(DEV == "cuda"))
        X.append(run_loader(model, dl, len(ds), f"{name}/{dom}"))
        Y.append(remap[np.asarray(ds.targets)])
        Dm.append(np.full(len(ds), di))
    out.mkdir(parents=True, exist_ok=True)
    np.save(out / "x.npy", np.concatenate(X))
    np.save(out / "y.npy", np.concatenate(Y).astype(np.int64))
    (out / "domains.json").write_text(json.dumps(domains))
    (out / "classes.json").write_text(json.dumps(classes))
    np.save(out / "d.npy", np.concatenate(Dm).astype(np.int64))      # último: marca como completo
    log.info(f"  {name}: {sum(len(y) for y in Y)} imagens -> {out}")


def pacs_hf(args):
    """PACS a partir do espelho no Hugging Face (flwrlabs/pacs: imagem, domínio, classe), 9991 imagens."""
    import io
    import pandas as pd
    from huggingface_hub import snapshot_download
    from PIL import Image
    from torch.utils.data import DataLoader, Dataset
    out = FEATS / "PACS"
    if (out / "d.npy").exists():
        log.info(f"PACS: features já existem em {out}")
        return
    log.info("PACS: download do Hugging Face (flwrlabs/pacs) ...")
    local = snapshot_download(repo_id="flwrlabs/pacs", repo_type="dataset", local_dir=str(DOMAINBED / "pacs_hf"))
    if args.download_only:
        return
    files = sorted(Path(local).rglob("*.parquet"))
    if not files:
        raise RuntimeError(f"não encontrei ficheiros parquet em {local}")
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    domains = sorted(df["domain"].astype(str).unique())
    dom = df["domain"].astype(str).map({k: i for i, k in enumerate(domains)}).to_numpy().astype(np.int64)
    y = df["label"].to_numpy().astype(np.int64)
    imgs = [v["bytes"] if isinstance(v, dict) else v for v in df["image"]]
    log.info(f"  PACS: {len(df)} imagens, domínios {domains}, {len(np.unique(y))} classes")
    model, tf = resnet()

    class DS(Dataset):
        def __len__(self):
            return len(imgs)

        def __getitem__(self, i):
            return tf(Image.open(io.BytesIO(imgs[i])).convert("RGB")), 0

    dl = DataLoader(DS(), batch_size=args.batch_size, num_workers=0, shuffle=False)
    x = run_loader(model, dl, len(imgs), "PACS")
    out.mkdir(parents=True, exist_ok=True)
    np.save(out / "x.npy", x)
    np.save(out / "y.npy", y)
    (out / "domains.json").write_text(json.dumps(domains))
    np.save(out / "d.npy", dom)
    log.info(f"  PACS: features -> {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datasets", nargs="+", default=["waterbirds", "celebA", "civilcomments", "PACS", "VLCS"])
    ap.add_argument("--batch_size", type=int, default=256)
    ap.add_argument("--text_batch", type=int, default=256)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--download-only", action="store_true")
    args = ap.parse_args()
    setup_logging()
    DATA.mkdir(parents=True, exist_ok=True)
    log.info(f"dados em {DATA}")
    log.info(f"device {DEV} {torch.cuda.get_device_name(0) if DEV == 'cuda' else ''} | torch {torch.__version__}")
    status = {}
    for name in args.datasets:
        t0 = time.time()
        try:
            if name == "waterbirds" and any((p / "test_g.npy").exists() for p in (DATA / "waterbirds_feats", ROOT / "data" / "waterbirds_feats")):
                log.info("waterbirds: a usar as features da grelha principal (waterbirds_feats)")
            elif name in ("waterbirds", "celebA"):
                wilds_images(name, args)
            elif name == "civilcomments":
                civilcomments(args)
            elif name == "PACS":
                pacs_hf(args)
            elif name in GDRIVE:
                domainbed(name, args)
            else:
                raise ValueError(f"dataset desconhecido: {name}")
            status[name] = f"ok ({time.time() - t0:.0f}s)"
        except Exception:
            status[name] = "FALHOU"
            log.error(f"{name} FALHOU (os outros continuam):\n{traceback.format_exc()}")
        finally:
            if DEV == "cuda":
                torch.cuda.empty_cache()
    log.info("RESUMO: " + "; ".join(f"{k}: {v}" for k, v in status.items()))
    sys.exit(0 if all(v.startswith("ok") for v in status.values()) else 1)


if __name__ == "__main__":
    main()
