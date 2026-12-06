# LfF (Learning from Failure)

- **Referência:** Junhyun Nam, Hyuntak Cha, Sungsoo Ahn, Jaeho Lee, Jinwoo Shin. "Learning from Failure: Training Debiased Classifier from Biased Classifier". NeurIPS 2020. arXiv: https://arxiv.org/abs/2007.02561 (v2, 23 nov 2020). Proceedings: https://papers.nips.cc/paper_files/paper/2020/file/eddc3427c5d77843c2253f1e799fe933-Paper.pdf
- **Repo oficial:** https://github.com/alinlab/LfF, commit `e66796ec117ea52d2e44176055b7ef7959680a1b` (22 out 2020). O README diz "Official PyTorch implementation" e cita o artigo. O artigo não liga para este repo (só para `alinlab/BAR`, o dataset, na mesma organização do laboratório de J. Shin, KAIST). Considero-o oficial.
- **Nota de método:** o download direto do PDF (arXiv e NeurIPS) foi bloqueado pelo proxy; as citações vêm do WebFetch sobre os PDFs (páginas impressas da versão NeurIPS; apêndices só existem na v2 do arXiv, sem página confirmada).

## O que faz
Treina em simultâneo dois modelos: um enviesado f_B com Generalized Cross Entropy (GCE), que amplifica o atalho "fácil", e um modelo f_D com CE ponderada por W(x) = CE_B / (CE_B + CE_D), que dá mais peso aos exemplos onde f_B falha (presumivelmente bias-conflicting).

## De que precisa
- Etiquetas de ambiente/grupo no treino: **não**.
- Etiquetas de grupo na validação: o artigo não descreve conjunto de validação nem seleção de modelo (NÃO CONFIRMADO no texto). No código, o "valid" é o próprio conjunto de teste e guarda-se o último checkpoint (ver abaixo).
- Modelo de referência: sim, mas não é fixo; é o f_B treinado em paralelo com GCE (não um ERM pré-treinado).
- Pressuposto forte: o viés é mais fácil de aprender que a tarefa e é aprendido primeiro; existem exemplos bias-conflicting.
- Hiperparâmetros críticos: q da GCE (0.7, herdado de Zhang & Sabuncu), decaimento da EMA das perdas (0.7), Adam, lr 1e-3 (CMNIST, C-CIFAR10) / 1e-4 (CelebA, BAR), batch 256, épocas 100/200/50/90.

## Onde falha / limitações
- Depende de o viés ser "maligno" e mais fácil que o alvo; se não for, a GCE não isola o atalho (pressuposto explícito, sem experiência de falha no artigo).
- Assume existência de exemplos bias-conflicting; o próprio artigo admite que o ganho de risco é difícil de avaliar.
- No CelebA (HeavyMakeup) o Group DRO, com etiquetas, ganha no conjunto não enviesado.
- Usar f_B treinado com CE em vez de GCE não ajuda (ablação), logo o método depende da escolha da perda do modelo enviesado.
- Evidente (inferência nossa, não discutido no artigo): o critério "alta perda em f_B" não distingue exemplos bias-conflicting de exemplos com **ruído de etiqueta**, que também têm perda alta. O Colored MNIST do LfF não tem ruído de etiqueta (make_dataset.py:102-146, cor = atributo, etiqueta = dígito original), ao contrário do CMNIST de Arjovsky (25% de ruído). É provável que sofra do mesmo problema que suspeitamos no EIIL.
- Sem validação separada no código; seleção implícita sobre o teste é possível.

## Relação com o Fishr-EI
Parecido: ambos dispensam etiquetas de ambiente e usam um modelo de referência enviesado para encontrar os exemplos que contrariam o atalho. Diferente: o LfF usa a perda por exemplo (ordem zero), repesa de forma contínua e treina o modelo de referência em conjunto (GCE); o Fishr-EI usa estatísticas de segunda ordem dos gradientes de um ERM fixo, faz uma partição dura em 2 ambientes e depois aplica a penalização de invariância do Fishr.

## Linha para o slide
LfF: modelo enviesado (GCE) aponta exemplos difíceis; repesa-os no modelo final, sem etiquetas de viés nem ambientes.

## Evidência
| Afirmação | Secção/página | Frase exata |
|---|---|---|
| Dependência do atalho surge cedo no treino | Abstract, p. 1 | "such reliance is most prominent during the early phase of training." |
| Definição de viés maligno | §2.2, p. 3 | "this bias is malignant if a model trained on D suffers performance degradation" |
| Perda dos exemplos alinhados cai depressa | §2.3, p. 4 | "The loss of bias-aligned samples quickly declines to zero." |
| Usa GCE de [28] (Zhang & Sabuncu 2018) | §3, p. 4 | "we use the following generalized cross entropy (GCE) [28] loss" |
| q controla a amplificação | §3, p. 5 | "q ∈ (0, 1] is a hyperparameter that controls the degree" |
| W(x) perto de 1 para exemplos conflituantes | §3, p. 5 | "result in large weight (close to 1) for training debiased model." |
| Treino conjunto dos dois modelos | §3 | "our algorithm simultaneously trains a pair of neural networks" |
| Não precisa de etiquetas de viés | §1, p. 2 | "Our scheme does not require expensive supervision on the bias" |
| Avaliação em conjuntos não enviesado e conflituante | §2.1, p. 3 | "we consider two types of evaluation datasets: the unbiased and bias-conflicting evaluation sets" |
| CMNIST 95% alinhado: Vanilla 77.63, LfF 85.39 (não enviesado) | Tabela 2, p. 7 | NÃO CONFIRMADO verbatim (valores via WebFetch) |
| Comparável a Group DRO, que usa etiquetas | §4.2 | "our model is comparable to Group DRO, which requires explicit labeling" |
| Group DRO ganha em HeavyMakeup | §4.2 | "even outperforms on the unbiased evaluation set when the target attribute is HeavyMakeup" |
| Ablação: f_B com CE não ajuda | §4 | "using the CE-trained model to compute relative difficulty does not help" |
| Pressupõe exemplos bias-conflicting | §5 (Related work), p. 9 | "We also assume the existence of bias-conflicting samples" |
| Conhecimento humano assumido é binário | §5 (Related work), p. 9 | "this is a yes/no type of knowledge" |
| Limitação reconhecida (Broader Impact) | Broader Impact, p. 10 | "assessing the reduction of potential risks by the proposed scheme can be a challenge" |
| EMA da perda com decaimento 0.7 | arXiv v2, Ap. C | "a fixed exponential decay hyperparameter 0.7" |
| q = 0.7 herdado | arXiv v2, Ap. C | "The GCE hyperparameter q=0.7 is simply taken from the original paper [28]." |
| Otimizador | arXiv v2, Ap. C | "We use Adam optimizer throughout all the experiments in the paper." |
| Épocas | arXiv v2, Ap. C | "We train the networks for 100, 200, 50, and 90 epochs" |
| MLP do CMNIST | arXiv v2, Ap. C | "three hidden layers where each hidden layer consists of 100 hidden units" |
| CelebA: split val oficial usado como teste | arXiv v2, Ap. A | "the official train-val split for training and test" |
| Normalização por classe da perda | Artigo | NÃO CONFIRMADO (não mencionada) |

## Código vs artigo
- **Normalização por classe não descrita no artigo:** antes de calcular W(x), a perda EMA de cada exemplo é dividida pela perda EMA máxima da sua classe, para f_B e f_D separadamente (train.py:203-219; util.py:45-47). W(x) usa estas perdas normalizadas e +1e-8 (train.py:222), não a CE instantânea da fórmula do §3.
- **EMA:** alpha=0.7 (train.py:136-137), coerente com o Ap. C. A primeira atualização copia a perda (util.py:42). A EMA é por índice de exemplo, logo o dataset precisa de devolver índices (`IdxDataset`, data/util.py:14-22).
- **GCE implementada pelo gradiente, com fator extra q:** `CE * q * p_y^q` com p_y destacado (module/loss.py:20, 24). O gradiente da GCE do artigo é p_y^q·∇CE; o código multiplica ainda por q (0.7). Com Adam o efeito é praticamente nulo, mas o valor da perda não é a GCE do artigo. q=0.7 fixo no construtor (module/loss.py:10).
- **Um só backward para os dois modelos:** loss = GCE_B.mean() + (W·CE_D).mean(), W destacado (train.py:226-241).
- **Sem validação; "valid" é o teste:** `eval` mapeia para split "valid" (data/util.py:113), que no CMNIST é o MNIST de teste com 10% alinhado, i.e. cor aleatória (make_dataset.py:116-122). Avalia-se no teste a cada época (train.py:269-272) e grava-se o último f_D (train.py:305-317).
- **Etiquetas de viés no código só para logging/avaliação** (train.py:180, 249-267, 154), não entram na perda. Correto face ao artigo.
- **CelebA:** config usa 200 épocas (config.py:88) contra 50 no artigo; weight decay 1e-4 (config.py:92) não referido (NÃO CONFIRMADO no artigo); alvo fixo índice 9 (BlondHair) e viés 20 (Male) (config.py:86-87), HeavyMakeup não configurado. ResNet18 pré-treinada com backbone congelado, só a `fc` treina (module/util.py:10-15); o artigo não o diz (NÃO CONFIRMADO).
- **Caminhos hardcoded:** `server_user` (config.py:48-51) e raiz do CelebA `/home/xxxx/datasets/CelebA` (data/util.py:115); é preciso editar para correr.
- **CMNIST:** ruído da cor com desvio [0.05, 0.02, 0.01, 0.005, 0.002] por severidade (data/colored_mnist_protocol.py:12); `make_dataset` só gera rácios conflituantes 5%, 2%, 1%, 0.5% (make_dataset.py:151), o rácio 0.9 em config.py:110-112 não é gerado. MLP 3x100 (module/mlp.py:7-15) coerente com Ap. C; divide a entrada por 255 dentro do forward (module/mlp.py:18).
- **BAR não está no repo** (sem config nem loader); só CMNIST, Corrupted CIFAR-10 e CelebA.
- **Dependências antigas:** torch 1.4.0, sacred 0.8.1, numpy 1.18.2 (requirements.txt); `num_workers=16` fixo (train.py:78, 86).
