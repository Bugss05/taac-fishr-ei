# JTT (Just Train Twice)

- **Referência:** Evan Zheran Liu, Behzad Haghgoo, Annie S. Chen, Aditi Raghunathan, Pang Wei Koh, Shiori Sagawa, Percy Liang, Chelsea Finn. "Just Train Twice: Improving Group Robustness without Training Group Information". ICML 2021, PMLR 139. arXiv: https://arxiv.org/abs/2107.09044
- **Repo oficial:** https://github.com/anniesch/jtt (ligado na secção 6 do artigo, "Reproducibility"; o README.md:3-5 liga de volta ao artigo; `anniesch` = Annie S. Chen, coautora). Commit lido: `1de6cc5b65e56e8d4db9ad6beb27c3070ba3ee1b`.
- **Nota de método:** o download direto do PDF do arXiv foi bloqueado pelo proxy (403); o artigo foi lido via WebFetch (extração de texto). As citações abaixo vêm dessa extração; números de página não estavam visíveis, por isso dou só a secção.

## O que faz
Duas fases: (1) treina um ERM de identificação durante T épocas e define o conjunto de erros E (exemplos de treino mal classificados); (2) treina um segundo ERM com E sobreamostrado λ_up vezes.

## De que precisa
- Etiquetas de ambiente/grupo no treino: **não**.
- Etiquetas de grupo na validação: **sim**, para escolher T, λ_up e o early stopping pela pior-grupo na validação. Sem elas, a pior-grupo cai muito (Waterbirds 86.7% para 62.5%; CelebA 81.1% para 40.6%, Tabela 7).
- Modelo de referência: sim, o próprio ERM de identificação, propositadamente subtreinado/regularizado (T curto) para que E não fique vazio.
- Hiperparâmetros críticos: T (Waterbirds 60, CelebA 1, MultiNLI 2, CivilComments 2 épocas) e λ_up (100, 50, 6, 6). Restantes partilhados entre as duas fases.

## Onde falha / limitações
- Reconhecidas: depende de validação com grupos ou representativa da mudança de distribuição (secção 6); perde exatidão média face ao ERM (Tabela 1: CelebA 95.6% para 88.0%); sem análise teórica de quando funciona (secção 6).
- Evidentes (não discutidas no artigo): E tem precisão baixa para o pior grupo (2.2% a 19.1%, Tabela 2), ou seja, E é sobretudo "outros" exemplos difíceis; ruído de etiqueta não é tratado (a única menção a "noisy labels" é o título de uma referência), mas exemplos mal etiquetados caem por definição em E e são sobreamostrados λ_up vezes. É exatamente o regime da hipótese do grupo (ruído moderado no Colored MNIST). Se o ERM de referência memorizar o treino, E fica vazio, daí a sensibilidade a T.

## Relação com o Fishr-EI (e com a divisão `erm_errors`)
- A divisão `erm_errors` do projeto (`shared/fishr_ei.py:193-206`, `cmnist/splits.py:58-62`) é o passo 1 do JTT tal e qual: ambiente 1 = exemplos que o ERM de referência erra, ambiente 0 = os que acerta (equivalente a E e ao seu complemento). A diferença está no uso: o JTT sobreamostra E e treina ERM; nós damos {E, não E} ao Fishr como 2 ambientes. Serve de baseline "ingénua" de inferência de ambientes, de custo zero.
- Parecido com o Fishr-EI: ambos partem de um ERM de referência fixo e produzem uma partição binária sem etiquetas de grupo. Diferente: o JTT usa só a predição (0/1, ordem zero); o EIIL usa a média dos gradientes (primeira ordem); o Fishr-EI usa a variância dos gradientes por exemplo (segunda ordem), coerente com a penalização que o Fishr depois aplica.

## Linha para o slide
JTT: treina ERM, recolhe os exemplos errados e sobreamostra-os; sem grupos no treino, mas precisa de grupos na validação.

## Evidência
| Afirmação | Secção | Frase exata curta |
|---|---|---|
| Não precisa de grupos no treino | Sec. 4, 1.ª frase | "a simple two-stage approach that does not require group annotations at training time" |
| Precisa de grupos na validação | Resumo | "only requiring group annotations on a small validation set in order to tune hyperparameters" |
| E = erros do modelo de identificação | Sec. 4, Alg. 1, Eq. 7 | "Construct the error set E of training examples misclassified by" |
| Sobreamostragem em vez de pesos | Sec. 4 | "we simply upsample the examples from the error set" |
| λ_up = 1 recupera o ERM | Sec. 4 | "recovers ERM, so JTT should perform at least as well as ERM" |
| T limitado para não sobreajustar | Sec. 4 | "This prevents it from potentially overfitting the training data" |
| Intuição: ERM regularizado erra os piores grupos | Sec. 1 | "sufficiently-regularized ERM models tend to incur high worst-group training error" |
| Recall de E para o pior grupo alto | Sec. 5.3 | "high worst-group recall, ranging from 67.1% to 96.9%" |
| Precisão de E baixa (2.2% a 19.1%) | Sec. 5.3, Tabela 2 | NÃO CONFIRMADO como frase; valores da tabela |
| Sem grupos na validação, cai muito | Sec. 5.4, Tabela 7 | "worst-group test accuracies on Waterbirds and CelebA plummet" |
| Métodos sem grupos no treino ainda precisam de grupos na validação | Sec. 5.4 | "they still require validation group annotations in order to have high worst-group test accuracy" |
| Dependência da validação | Sec. 6 | "rely on a validation set that is representative of the distribution shift" |
| Custo em exatidão média | Sec. 5.2 | "come at only a modest drop in average accuracy" |
| Hiperparâmetros partilhados entre fases | Apêndice A | "share the same hyperparameters, with two exceptions" |
| Seleção pela pior-grupo na validação | Apêndice A | "early stop based on highest worst-group accuracy on the validation set" |
| Waterbirds: T e λ_up | Apêndice A | "yields T=60 epochs and λup=100" |
| Falta teoria | Sec. 6 | "a better theoretical understanding of when and why JTT works would help" |
| Melhor que LfF | Sec. 2 | "despite its simplicity, JTT performs better than LfF" |
| Resultados (média / pior grupo): Waterbirds ERM 97.3/72.6, JTT 93.3/86.7, GroupDRO 93.5/91.4; CelebA ERM 95.6/47.2, JTT 88.0/81.1, GroupDRO 92.9/88.9 | Tabela 1 | valores da tabela |
| Ruído de etiqueta não analisado | todo o artigo | NÃO CONFIRMADO (só aparece no título de uma referência) |
| EIIL não é citado | todo o artigo | NÃO CONFIRMADO (segundo a extração; trabalho concorrente, ICML 2021) |

## Código vs artigo
1. **E vem das predições do passe de treino, não de uma avaliação de f_id.** `process_training.py:31-33` lê `output_train_epoch_{T}.csv`, escrito em `train.py:139-143` durante a época de treino (`model.train()` em `train.py:44-45`, predições por batch em `train.py:85-97`, antes de cada `optimizer.step()` em `train.py:117/122`). Logo E mistura pesos de vários momentos da época e o modo treino (dropout/BN). O Alg. 1 sugere avaliar f_id já treinado. Relevante para nós: a nossa `erm_errors` usa as predições do ERM de referência final.
2. **Fator efetivo é λ_up + 1.** `run_expt.py:97-101` concatena o treino original com `list(aug_indices) * up_weight_factor`, pelo que cada exemplo de E aparece λ_up + 1 vezes (o Alg. 1 diz λ_up vezes e "all other examples once").
3. **Possível desvio de uma época em T.** `run_expt.py:174` põe `epoch_offset = 0`; `--final_epoch T` lê a época de índice T (a T+1-ésima). README.md:87 usa `--final_epoch 1` no CelebA, o artigo diz T=1 época.
4. **Grelha de λ_up fixa.** `generate_downstream.py:88` gera só `[20, 50, 100]`; o artigo escolhe λ_up=6 (MultiNLI, CivilComments) e o README.md:104 e :119 mostram `upweight_4` e `upweight_6`. É preciso editar o código.
5. **Overrides por dataset ignoram a linha de comandos.** `generate_downstream.py:245-246, 253, 263, 266, 275` fixam batch e épocas; CivilComments fica com 3 épocas (artigo: até 5). CelebA não define batch (`generate_downstream.py:249-256`), fica o default 64 (`:176`); artigo: 128.
6. **README inconsistente com o artigo.** README.md:73 vs :75 (`final_epoch 60` vs pasta `final_epoch50`, Waterbirds); README.md:102 MultiNLI fase JTT com lr 1e-5 e wd 0.1 (artigo: 2e-5, sem l2); README.md:113 CivilComments fase ERM com lr 2e-5, wd 0, batch 24 (artigo: 1e-5, 0.01, 16, partilhados).
7. **Precisa de atributos de grupo do treino para correr.** `process_training.py:37-79` junta os metadados e calcula precisão/recall do "spurious" só para diagnóstico (não entra no treino); no CelebA há `assert` que dependem disso (`:47`, `:100-101`).
8. **Coerentes com o artigo:** otimizadores BERT (ERM com SGD via `generate_downstream.py:97` e `train.py:234`; JTT com AdamW em `train.py:225`); early stopping pela pior-grupo na validação, feito a posteriori em `analysis.py:105`. Nota: o teste é avaliado em todas as épocas (`train.py:304-332`), a seleção é feita depois.
9. Ambiente: `requirements.txt` fixa torch 1.6.0, torchvision 0.7.0, pytorch-transformers 1.2.0; sem Colored MNIST no repo (só Waterbirds, CelebA, MultiNLI, CivilComments).
