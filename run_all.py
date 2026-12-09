"""Run the experiments of the project, from a two-minute test to everything.

    python run_all.py check        what this machine has, and what is missing
    python run_all.py quick        2 minutes: one seed of Colored MNIST
    python run_all.py cmnist       one or more steps, by name
    python run_all.py all          everything: most of a day on a GPU

Nothing here touches the saved results. The code is copied to a separate work folder (by default
taac_run, next to this one; set TAAC_WORK to change it) and the data, the models and the new
results all go there. Every step can be stopped and started again.
"""
import importlib.metadata as im
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = Path(os.environ.get("TAAC_WORK", ROOT.parent / "taac_run"))
PY = os.environ.get("TAAC_PYTHON", sys.executable)      # another environment for the training, if needed
NOISE_SETS = ["waterbirds", "celebA", "civilcomments", "PACS"]
CODE = ["cmnist", "waterbirds", "noise_study", "shared", "theory", "notebooks"]
# Saved files that a step needs, or that no step produces (images of the report, the official-code run).
KEEP = ["samples", "cmnist/inference_hparams.json", "cmnist/fishr_reproduction.md", "cmnist/checkpoint2_sweep.csv"]

# name: (what it does, time on our GPU, commands)
STEPS = {
    "toy": ("Fishr-EI on a tiny synthetic example", "5 s, CPU", [["theory/toy/lin.py"]]),
    "quick": ("Colored MNIST: the five splits, one seed", "2 min", [
        ["cmnist/reference.py", "--noises", "0.05", "--seeds", "0"],
        ["cmnist/run_grid.py", "--noises", "0.05", "--seeds", "0"]]),
    "cmnist": ("Colored MNIST: main results, XAI and failure diagnostic (sections 6 to 8)", "2 h 30", [
        ["cmnist/reference.py"],
        ["cmnist/select_inference.py"],
        ["cmnist/run_grid.py"], ["cmnist/xai.py"],
        ["cmnist/diag_sweep.py", "--noises", "0.05", "0.25"], ["cmnist/mechanism.py"]]),
    "cmnist_lambda": ("Colored MNIST: other values of lambda (section 8.4)", "1 h 15", [
        ["cmnist/lambda_sweep.py", "--ref-dir", "data/cmnist", "--lams", "0", "100", "1000", "10000"],
        ["cmnist/lambda_sweep.py", "--ref-dir", "data/cmnist", "--splits", "erm_errors", "--lams", "91257.18613115903"]]),
    "waterbirds": ("Waterbirds: download, features, main results and controls (section 6)", "1 h + download", [
        ["waterbirds/download_data.py"], ["waterbirds/extract_features.py"], ["waterbirds/reference.py"],
        ["waterbirds/run_grid.py", "--resume"], ["waterbirds/control_lambda0.py"], ["waterbirds/xai_surrogate.py"]]),
    "noise_data": ("Download CelebA, CivilComments and PACS and extract their features", "1 to 2 h + download", [
        ["noise_study/prepare.py", "--workers", "4", "--datasets"] + NOISE_SETS]),
    "noise_study": ("Label noise on four datasets, 15 settings (section 9)", "one night", [
        ["noise_study/orchestrate.py", "--workers", "1", "--datasets"] + NOISE_SETS]),
    "repair": ("Can Fishr-EI be repaired? (section 9.4)", "1 h 45", [
        ["-m", "noise_study.repair"], ["-m", "noise_study.analyze_extra"]]),
}
FULL = ["cmnist", "cmnist_lambda", "waterbirds", "noise_data", "noise_study", "repair"]
NEEDS = {"cmnist_lambda": ["cmnist"], "noise_data": ["waterbirds"], "noise_study": ["noise_data"], "repair": ["noise_study", "cmnist_lambda"]}


def environment():
    data = WORK / "data"
    env = dict(os.environ, TAAC_DATA=str(data), PYTHONUTF8="1", PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    for k, v in dict(MNIST_ROOT=data / "mnist", TORCH_HOME=data / "cache" / "torch", HF_HOME=data / "cache" / "huggingface",
                     OPENBLAS_NUM_THREADS=4, OMP_NUM_THREADS=4).items():
        env.setdefault(k, str(v))
    return env


def prepare_work():
    """Copy the code, and the few saved files the steps need, to the work folder (first time only)."""
    if (WORK / ".ready").exists():
        return
    skip = shutil.ignore_patterns("__pycache__", "*.ipynb")
    for d in CODE:
        shutil.copytree(ROOT / d, WORK / d, dirs_exist_ok=True, ignore=skip)
    for nb in (ROOT / "notebooks").glob("*_final.ipynb"):
        shutil.copy2(nb, WORK / "notebooks")
    for k in KEEP:
        src, dst = ROOT / "results" / k, WORK / "results" / k
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst, dirs_exist_ok=True) if src.is_dir() else shutil.copy2(src, dst)
    for f in ("grid_val.csv", "diagnostics.csv", "selected_hparams.json"):   # saved output that lives next to the code
        (WORK / "waterbirds" / f).unlink(missing_ok=True)
    (WORK / "data").mkdir(exist_ok=True)
    (WORK / ".ready").write_text("ok")


def command(args):
    """Run one script in the work folder and show its output as it comes."""
    print("$ python", " ".join(args), flush=True)
    p = subprocess.Popen([PY] + args, cwd=WORK, env=environment(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace")
    try:
        for line in p.stdout:
            if line.strip() and "%|" not in line:        # no download progress bars
                print("   ", line.rstrip().replace(str(WORK), WORK.name), flush=True)
    except KeyboardInterrupt:
        p.kill()
        raise
    if p.wait():
        raise RuntimeError(f"{args[0]} failed (exit code {p.returncode}). See the troubleshooting section of SETUP.md.")


def run(name, on=True):
    """Run one step. With on=False only say what it would do."""
    what, how_long, cmds = STEPS[name]
    if not on:
        print(f"Skipped: {name} ({what}; {how_long}).")
        return
    prepare_work()
    for dep in NEEDS.get(name, []):
        if not (WORK / f".done_{dep}").exists():
            raise RuntimeError(f"'{name}' needs '{dep}' first: python run_all.py {dep}")
    t0 = time.time()
    print(f"=== {name}: {what} (about {how_long})")
    for c in cmds:
        if c[0] == "waterbirds/extract_features.py" and (WORK / "data" / "waterbirds_feats" / "test_g.npy").exists():
            print("features already extracted")
            continue
        command(c)
    (WORK / f".done_{name}").write_text(time.strftime("%Y-%m-%d %H:%M"))
    print(f"=== {name}: done in {(time.time() - t0) / 60:.1f} min")


def check():
    """What this machine has. Returns True if PyTorch is installed."""
    code = ("import sys\nprint('Python', sys.version.split()[0])\n"
            "import torch\nprint('PyTorch', torch.__version__, '| GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'none (slow)')")
    p = subprocess.run([PY, "-c", code], capture_output=True, text=True)
    print(p.stdout.strip() or p.stderr.strip().splitlines()[-1])
    need = ["numpy", "pandas", "scipy", "scikit-learn", "torchvision", "wilds", "transformers", "pyarrow"]
    code = "import importlib.metadata as m\nfor k in %r:\n  try: print(k, m.version(k))\n  except Exception: print(k, 'MISSING')" % need
    print(", ".join(subprocess.run([PY, "-c", code], capture_output=True, text=True).stdout.split("\n")).strip(", "))
    disk = WORK if WORK.exists() else next(q for q in WORK.parents if q.exists())
    print(f"Work folder: {WORK.name} | free space there: {shutil.disk_usage(disk).free / 1e9:.0f} GB (the full run needs about 20)")
    for name, (what, how_long, _) in STEPS.items():
        print(f"  [{'done' if (WORK / f'.done_{name}').exists() else '    '}] {name:14s} {how_long:20s} {what}")
    return p.returncode == 0


def compare():
    """The numbers of the work folder next to the saved ones, for the same seeds."""
    import pandas as pd
    rows = []
    for f, metric in (("cmnist.csv", "test_acc"), ("waterbirds.csv", "worst_group_acc")):
        if not (WORK / "results" / "raw" / f).exists():
            continue
        new, old = (pd.read_csv(d / "results" / "raw" / f) for d in (WORK, ROOT))
        for (s, m), g in new.groupby(["setting", "method"], sort=False):
            o = old[(old.setting == s) & (old.method == m)][metric] * 100
            if len(o):
                rows.append({"dataset": f[:-4], "setting": s, "split": m, "seeds run": len(g), "yours (%)": round(100 * g[metric].mean(), 1),
                             "saved, mean of 10 seeds (%)": round(o.mean(), 1), "saved, lowest and highest seed (%)": f"{o.min():.1f} to {o.max():.1f}"})
    return pd.DataFrame(rows)


def main(names):
    if names == ["check"]:
        sys.exit(0 if check() else 1)
    for n in (FULL if names == ["all"] else names):
        if n not in STEPS:
            sys.exit(f"unknown step '{n}'. Steps: check, all, {', '.join(STEPS)}")
        if names == ["all"] and (WORK / f".done_{n}").exists():
            print(f"{n}: already done")
            continue
        run(n)
    if (WORK / "results" / "raw").exists():
        print(compare().to_string(index=False))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):      # the Windows console is not UTF-8 by default
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
