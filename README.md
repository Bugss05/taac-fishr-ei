# taac-fishr-ei

TAAC, entrega final: limitação do Fishr sem etiquetas de ambiente e proposta Fishr-EI.

## Começar por aqui

| Quero | Abrir |
|---|---|
| **ler o trabalho** | `notebooks/TAAC_FishrEI_final.ipynb` (já executado, não é preciso instalar nada) e `slides/` |
| **correr o código** | **[SETUP.md](SETUP.md)** (instalação e downloads), depois `notebooks/TAAC_FishrEI_run.ipynb` ou duplo clique em `RUN_ALL.bat` (teste de 2 minutos) |
| ver os testes estatísticos | `notebooks/TAAC_FishrEI_tests.ipynb` |

Correr tudo demora a maior parte de um dia numa GPU e usa cerca de 20 GB de disco. Por isso os resultados vão guardados em `results/`.

## Estrutura
```
external/    clones dos repos oficiais (fishr, eiil). NÃO editar, fora do git
shared/      results_io.py (formato único dos CSV), seeds.py, plotting.py
theory/      literatura, demonstrações, protocolo, exemplo sintético
cmnist/      Colored MNIST
waterbirds/  Waterbirds sobre features da ResNet-50
noise_study/ estudo de ruído (4 datasets) e reparação
results/     raw/ (um CSV por experiência), figures/ (PNG/PDF para os slides)
notebooks/   TAAC_FishrEI_final (relatório), _run (correr), _tests (testes)
slides/      apresentação final
```

## Instalar e correr

Está tudo em [SETUP.md](SETUP.md). `python run_all.py` corre as experiências numa pasta à parte (`taac_run`), sem mexer em `results/`.
Os passos de cada dataset estão em [cmnist/README.md](cmnist/README.md) e [noise_study/README.md](noise_study/README.md).
O código oficial do Fishr usa um ambiente próprio (`environment-fishr.yml`) e os repositórios em `external/`:
```
git clone https://github.com/alexrame/fishr external/fishr
git clone https://github.com/ecreager/eiil external/eiil
```

Nomes das divisões (coluna `method`): `true`, `random`, `erm_errors`, `eiil`, `fishr_ei`; no Waterbirds há ainda `erm` (referência)
e `erm_control` (ERM parado no passo 300). `setting` = nível de ruído no Colored MNIST, `default` no Waterbirds.

## Estatística (`shared/stats.py`)
Média e IC a 95% (t de Student sobre as seeds), Wilcoxon bilateral emparelhado por seed, `G = (nossa - aleatória) / (verdadeira - aleatória)`.
Holm em **duas famílias**, por dataset: *principal* (decide a regra de sucesso) = Fishr-EI vs EIIL e Fishr-EI vs erros do ERM,
em cada cenário (CMNIST 3 ruídos x 2 = 6 testes; Waterbirds 2); *secundária* (exploratória, ver o notebook de testes) = todas as outras comparações,
com o seu próprio Holm. Com 5 seeds o p mínimo do Wilcoxon é 0.0625, por isso o Waterbirds usa 10.

## Seleção de hiperparâmetros
Só na validação, nunca no teste. Waterbirds: lambda, l2 e (EIIL) passos/lr da inferência pela worst-group da validação oficial,
média das seeds (`waterbirds/selected_hparams.json`). A inferência do Fishr-EI não tem hiperparâmetros (procura combinatória).

Formato dos resultados: `dataset,method,setting,seed,train_acc,test_acc,worst_group_acc,partition_purity`.
