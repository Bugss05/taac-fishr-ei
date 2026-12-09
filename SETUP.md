# Setup: installing, downloading and running

**To read the project you need to install nothing.** The notebooks in `notebooks/` are already executed and all our results are saved in `results/`. This page is for running the experiments again.

| You want to | Do this | Time | Download |
|---|---|---|---|
| read the report | open `notebooks/TAAC_FishrEI_final.ipynb` | none | none |
| rebuild its tables and figures | install (step 1), then *Run all* in that notebook | under 1 min, CPU | none |
| **see the method run** | install (step 1), then `notebooks/TAAC_FishrEI_run.ipynb` or `RUN_ALL.bat` | **2 min, GPU** | **12 MB** |
| run everything | the same, with the full steps on (step 4) | most of a day, GPU | several GB |

## Why we do not ask you to run everything

The full study trains **several hundred models** on five datasets, with 10 seeds each:

* **Time.** About 8 hours for Colored MNIST, Waterbirds and the extra experiments, plus one night for the four-dataset noise study, on an AMD RX 9070 XT. A CPU is not practical.
* **Size.** Four image and text datasets have to be downloaded, and every example goes once through a pretrained network. The data, the extracted features and the saved models take about 20 GB of disk.

So we deliver the results, the code that made them, and a 2-minute test that runs the whole method on one case.

## 1. Install (once)

Python 3.12 is what we used. Open a terminal in this folder (on Windows, the *Anaconda Prompt*).

**a) Create and activate the environment**

```
conda env create -f environment.yml
conda activate taac-fishr-ei
```

Without conda: `python -m venv .venv`, then `.venv\Scripts\activate`.

**b) Install PyTorch, one line, according to your graphics card**

| Card | Command |
|---|---|
| NVIDIA | `pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126` |
| none (quick test only, slow) | `pip install torch torchvision` |
| AMD | follow AMD's ROCm instructions for your system; we used PyTorch 2.9 with ROCm 7.2 |

**c) Install the rest**

```
pip install -r requirements.txt
```

**d) Check**

```
python run_all.py check
```

It prints the Python and PyTorch versions, the GPU it found, any missing package and the steps already done.

## 2. Quick test (2 minutes)

Any one of these:

* open `notebooks/TAAC_FishrEI_run.ipynb` and *Run all*;
* `python run_all.py quick`;
* double-click `RUN_ALL.bat` (Windows, if `python` is the one of step 1; otherwise call it from the Anaconda Prompt).

It downloads MNIST, trains the reference model, builds the five splits for one seed of Colored MNIST, trains Fishr on each and prints the result next to ours.

**Nothing overwrites our results.** The code is copied to a new folder, `taac_run`, next to this one, and data and results go there. To put it elsewhere, set `TAAC_WORK`. Delete the folder when you are done.

## 3. Downloads

They are **automatic**: each step fetches what it needs, once, into `taac_run/data`. No account is needed.

| Dataset | From | Download (approx.) | Fetched by the step |
|---|---|---|---|
| MNIST (for Colored MNIST) | torchvision | 12 MB | `quick`, `cmnist` |
| Waterbirds | WILDS | 1 GB | `waterbirds` |
| CelebA | WILDS | 1.3 GB | `noise_data` |
| CivilComments | WILDS | 90 MB | `noise_data` |
| PACS | Hugging Face | 200 MB | `noise_data` |
| ResNet-50 and DistilBERT (pretrained) | torchvision, Hugging Face | 400 MB | `waterbirds`, `noise_data` |

A sixth dataset we considered, VLCS, could not be downloaded (the public link is blocked), so it is not in the study.

## 4. Run everything

`python run_all.py all`, or `RUN_ALL.bat all`, or the last part of the run notebook. Steps can also be run one at a time, for instance `python run_all.py cmnist`. An interrupted step can be started again: the long ones continue where they stopped.

| Step | What it does | Report section | Time on our GPU |
|---|---|---|---|
| `cmnist` | Colored MNIST: 3 noise levels, 5 splits, 10 seeds; XAI; failure diagnostic | 6 to 8 | 2 h 30 |
| `cmnist_lambda` | Colored MNIST with other values of $\lambda$ | 8.4 | 1 h 15 |
| `waterbirds` | Waterbirds: features, 7 methods, 10 seeds, controls, XAI | 6 and 7 | 1 h + download |
| `noise_data` | downloads CelebA, CivilComments and PACS, extracts features | 9 | 1 to 2 h + download |
| `noise_study` | 4 datasets, up to 4 noise levels, 10 seeds | 9 | one night |
| `repair` | removing the suspicious examples first | 9.4 | 1 h 45 |

At the end it prints your numbers next to ours. They will be close, not identical: the Fishr penalty is multiplied by about 90,000, which amplifies the rounding differences between graphics cards. The *true environments* and *random split* rows are the stable ones.

## 5. The .bat files

| File | What it does |
|---|---|
| `RUN_ALL.bat` | **start here.** Double-click: the 2-minute test. `RUN_ALL.bat all`: everything. `RUN_ALL.bat waterbirds`: one step |
| `noise_study/1_instalar.bat` to `4_correr_noite.bat` | the four files we used ourselves for the noise study: install, download, a test on tiny data, the full night. They cover **only** section 9, and need `set TAAC_DATA=<folder for the data>` first. They work inside this folder, where our results already exist, so file 4 skips what is done |

## 6. If something fails

| Message | What to do |
|---|---|
| `GPU: none (slow)` but there is an NVIDIA card | PyTorch was installed without GPU support: `pip uninstall torch torchvision`, then step 1b again |
| `No module named ...` | the environment is not active (`conda activate taac-fishr-ei`) or step 1c is missing |
| `'noise_study' needs 'noise_data' first` | run the step it names, or `python run_all.py all` |
| `AttributeError` or `ImportError` inside `wilds` | pandas 3 was installed: `pip install "pandas<3"` |
| a download stops halfway | run the same step again |
| the notebook uses another Python | *Kernel > Change kernel*, or set `TAAC_PYTHON` to the path of the right `python.exe` |
| you want to start from zero | delete the `taac_run` folder |
