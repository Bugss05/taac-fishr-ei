# taac-fishr-ei

TAAC, Checkpoint 2 (11 de novembro): limitação do Fishr sem etiquetas de ambiente e proposta Fishr-EI.
Divisão de tarefas no PDF desta pasta.

## Estrutura
```
external/    clones dos repos oficiais (fishr, eiil). NÃO editar, fora do git
shared/      results_io.py (formato único dos CSV), seeds.py, plotting.py
theory/      Pessoa A: formulação, literatura, protocolo, toy_2d.ipynb
cmnist/      Pessoa B: Colored MNIST
waterbirds/  Pessoa C: Waterbirds sobre features da ResNet-50
data/        dados e features, fora do git
results/     raw/ (um CSV por experiência), figures/ (PNG/PDF para os slides)
notebooks/   checkpoint2_summary.ipynb
```
Cada pessoa só escreve na sua pasta e em `results/`.

## Instalar
Ambiente principal (Python 3.10+), com conda:
```
conda env create -f environment.yml && conda activate taac-fishr-ei
```
ou com venv (Windows):
```
python -m venv .venv
.venv\Scripts\python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
.venv\Scripts\python -m pip install wilds pandas matplotlib pillow tabulate jupyter ipykernel scipy scikit-learn nbformat nbconvert pytest
```
Ambiente do repo oficial do Fishr (Pessoa B): `conda env create -f environment-fishr.yml`.

Repos externos:
```
git clone https://github.com/alexrame/fishr external/fishr
git clone https://github.com/ecreager/eiil external/eiil
```

## Correr, por ordem (entrega)
1. Instalar o ambiente (ver acima; o `environment.yml` já inclui scipy, scikit-learn, nbformat e pytest).
2. Waterbirds (Pessoa C), por ordem: `python waterbirds/download_data.py`, `python waterbirds/extract_features.py`
   (único passo pesado, GPU; ou usar as features float16 do zip), `python waterbirds/reference.py` (ERM de referência
   por seed -> `data/waterbirds/ref_*.npz`), `python waterbirds/run_grid.py` (5 divisões x 10 seeds ->
   `results/raw/waterbirds.csv`), `python waterbirds/xai_surrogate.py` (-> `results/xai/`).
3. Colored MNIST (Pessoa B): [cmnist/README.md](cmnist/README.md) (escreve `results/raw/cmnist.csv`).
4. `notebooks/final.ipynb`: por defeito só lê `results/raw/*.csv` e gera tabelas, testes e figuras
   (`RUN_EXPERIMENTS = True` volta a correr tudo, com `QUICK` para uma grelha mínima).
5. Testes: `python -m pytest tests -q`.

Nomes das divisões (coluna `method`, iguais nos dois datasets): `true`, `random`, `erm_errors`, `eiil`, `fishr_ei`;
no Waterbirds há ainda `erm` (referência) e `erm_control` (ERM parado no passo 300, controlo do calendário).
`setting` = nível de ruído no CMNIST, `default` no Waterbirds.

## Estatística (`shared/stats.py`)
Média e IC a 95% (t de Student sobre as seeds), Wilcoxon bilateral emparelhado por seed, `G = (nossa - aleatória) / (verdadeira - aleatória)`.
Holm em **duas famílias**, por dataset: *principal* (decide a regra de sucesso) = Fishr-EI vs EIIL e Fishr-EI vs erros do ERM,
em cada cenário (CMNIST 3 ruídos x 2 = 6 testes; Waterbirds 2); *secundária* (exploratória, anexo A6) = todas as outras comparações,
com o seu próprio Holm. Com 5 seeds o p mínimo do Wilcoxon é 0.0625, por isso o Waterbirds usa 10.

## Seleção de hiperparâmetros
Só na validação, nunca no teste. Waterbirds: lambda, l2 e (EIIL) passos/lr da inferência pela worst-group da validação oficial,
média das seeds (`waterbirds/selected_hparams.json`). A inferência do Fishr-EI não tem hiperparâmetros (procura combinatória).

Formato dos resultados: `dataset,method,setting,seed,train_acc,test_acc,worst_group_acc,partition_purity`.
