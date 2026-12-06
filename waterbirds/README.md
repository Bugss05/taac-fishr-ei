# Waterbirds (Pessoa C)

Limitação 1 em imagens reais: sem etiquetas de ambiente, o Fishr com divisão aleatória
colapsa para o ERM. Só se treina a última camada (regressão logística) sobre features fixas
da ResNet-50 (ImageNet, 2048-d).

## Instalar (ambiente principal, Python 3.10+)
```
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
pip install wilds pandas matplotlib pillow jupyter
```

## Correr, por ordem
```
python waterbirds/download_data.py          # ~2 GB para data/
python waterbirds/extract_features.py       # único passo pesado (GPU)
python waterbirds/reference.py              # ERM de referência por seed -> data/waterbirds/ref_{seed}.npz
python waterbirds/run_grid.py               # 5 divisões x 10 seeds -> results/raw/waterbirds.csv (~1h40 em GPU)
python waterbirds/xai_surrogate.py          # árvore substituta -> results/xai/waterbirds_surrogate.csv
```
`--quick` em `run_grid.py` testa o pipeline em minutos (2 seeds, grelha mínima).
`train_last_layer.py` fica como exploração (ERM / Fishr true / Fishr random); já não escreve em `results/raw/`.

## Divisões (coluna `method`)
`true`, `random` (já existiam), `erm_errors` (acertos vs erros do ERM de referência), `eiil` (`eiil.py`: maximização do
IRMv1 sobre os gradientes do ERM de referência) e `fishr_ei` (`shared/fishr_ei.py`). Mais `erm` (a referência) e
`erm_control` (ERM parado no passo 300, o controlo do calendário). `setting` = `default`.
O Fishr de cada divisão usa os mesmos passos, batch e lr; só muda o `env` de cada exemplo.

## Seleção de hiperparâmetros (só validação)
Por método, lambda in {1e2..1e6}, l2 in {1e-3, 1e-2, 1e-1} e, no EIIL, (passos, lr) da inferência in {(2000, 1e-2), (10000, 1e-3)}:
escolhe-se o conjunto com maior worst-group da VALIDAÇÃO oficial, média das 10 seeds. O teste só é lido para reportar.
O que foi escolhido fica em `selected_hparams.json`; a grelha completa em `grid_val.csv`; o tamanho dos grupos e a pureza
por (seed, divisão) em `diagnostics.csv`. O Fishr-EI não tem hiperparâmetros de inferência (procura combinatória).
O ERM de referência usa o l2 escolhido na validação (`data/waterbirds/ref_config.json`).

## Pureza
Medida contra "o fundo concorda com o pássaro" (g0, g3 = 1), com a melhor correspondência de rótulos. Tudo num grupo dá 0.95
(fração maioritária), por isso só conta acima disso. Em `true` e `random` é só descritiva.

## Grupos
`g = 2*y + place`: g0 terrestre/terra, g1 terrestre/água (minoritário),
g2 aquático/terra (minoritário), g3 aquático/água.
Treino (4795): 3498 / 184 / 56 / 1057. 10 seeds (com 5 pares o Wilcoxon nunca passa de p = 0.0625).

## Regra de construção dos ambientes (para a professora)
Ambientes verdadeiros (`--minority_frac_env2`, por defeito 0.9), por seed:
1. Cada grupo é baralhado com uma seed fixa (1000 + seed).
2. Grupos maioritários (g0, g3): 50% para o ambiente 1, 50% para o ambiente 2.
3. Grupos minoritários (g1, g2): 10% para o ambiente 1, 90% para o ambiente 2.

Efeito: ambiente 1 com atalho muito forte (~99% fundo = tipo de pássaro) e ambiente 2 com
atalho mais fraco (~90%). É a variação da força do atalho entre ambientes que o Fishr usa.
Ambientes aleatórios: o treino inteiro baralhado e dividido em duas metades, sem usar
grupos, logo ambos os ambientes têm a mesma força de atalho (~95%).

## Métricas
- `worst_group_acc`: mínima exatidão nos 4 grupos do teste.
- `test_acc`: média das exatidões por grupo ponderada pela distribuição dos grupos no TREINO
  (convenção do group_DRO/DFR; o teste é balanceado por grupo, a média simples seria enganadora).
  A média simples fica em `grid_val.csv` (`test_acc_unweighted`).
- Seleção de modelo: lambda e l2 pela worst-group accuracy da validação (média das seeds).
  Grelha: lambda em {1e1..1e5}, l2 em {1e-4, 1e-3, 1e-2}. Hiperparâmetros NÃO são os do artigo
  (o artigo do Fishr não tem Waterbirds).

## Validação do pipeline
O ERM tem de mostrar exatidão média alta e worst-group muito mais baixa. Para um número
externo: ERM com features fixas no artigo do DFR (citar a tabela exata depois de confirmar
no PDF; não copiar de memória).
