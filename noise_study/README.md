# Estudo de ruído de etiqueta (exploratório, depois da entrega)

Pergunta: o Fishr-EI funciona no Waterbirds porque lá não há etiquetas trocadas? Se for isso,
injetar ruído no Waterbirds deve estragá-lo, e um segundo dataset real sem ruído (CelebA) deve
comportar-se como o Waterbirds.

Mesmo protocolo da grelha principal do Waterbirds (`waterbirds/run_grid.py`): features fixas da
ResNet-50, regressão logística, 5 divisões (`true`, `random`, `erm_errors`, `eiil`, `fishr_ei`),
grelha λ × ℓ2 escolhida no worst-group da validação, 10 seeds. Única diferença: as etiquetas de
TREINO são trocadas com probabilidade η (gerador fixo por seed, encaixado entre níveis).
Validação e teste ficam limpos.

Não faz parte do pré-registo do Checkpoint 2: os testes são exploratórios.

## Correr (Windows, ambiente conda `rocm`)
1. `noise_study\setup_datasets.bat` (uma vez, a ver). Instala o `wilds` sem dependências (não
   mexe no PyTorch ROCm), descarrega e extrai as features do Waterbirds e do CelebA, verifica a
   GPU e corre um teste de 2 minutos. Demora 30 a 60 min, sobretudo o download.
2. `noise_study\run_overnight.bat`. Corre por ordem de prioridade: Waterbirds 0.10, 0.25,
   CelebA 0.00, 0.10, Waterbirds 0.05, 0.00. Cada trabalho demora mais ou menos o mesmo que a
   grelha principal do Waterbirds; com `set EIIL_MODE=long` antes, cerca de 15% menos.
   Pode-se interromper (Ctrl+C) e voltar a correr: retoma nas seeds que faltam.
   Enquanto corre, o Windows não suspende (o processo pede-o ao sistema; nada fica alterado).
3. De manhã: `results\noise_study\summary.md` e `wga_vs_noise.png` (o resumo é refeito depois
   de cada trabalho; `python noise_study\summarize.py` refaz à mão).

Um trabalho só: `python noise_study\run_noise.py --dataset celebA --noise 0.10 --resume`.

## Saídas, por trabalho (`results/noise_study/<dataset>_noise<η>/`)
`grid_val.csv` (toda a grelha), `diagnostics.csv` (por seed e divisão: tamanho do grupo pequeno,
pureza contra o atalho, taxa de etiquetas trocadas em cada grupo, concordância com a divisão pelos
erros), `selected_hparams.json`, `final.csv`, `manifest.json` (argumentos, GPU, versões, commit),
`run.log`.

## CelebA
y = cabelo loiro, atributo espúrio a = não homem (`a == y`: o atalho concorda). Grupos
g = 2y + a, como no Waterbirds; o grupo pior costuma ser homens loiros. Versão do group_DRO,
descarregada pelo pacote `wilds`.
