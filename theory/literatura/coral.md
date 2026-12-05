# CORAL (Deep CORAL)

## Referência completa
- Baochen Sun, Kate Saenko. "Deep CORAL: Correlation Alignment for Deep Domain Adaptation". ECCV 2016 Workshops (TASK-CV), LNCS 9915, pp. 443-450, 2016. arXiv: https://arxiv.org/abs/1607.01719
- Uso como algoritmo de DG: Ishaan Gulrajani, David Lopez-Paz. "In Search of Lost Domain Generalization". ICLR 2021. arXiv: https://arxiv.org/abs/2007.01434

## Repo oficial
- Deep CORAL: o artigo não tem link para código. Existe repo do grupo da Saenko, https://github.com/VisionLearningGroup/CORAL, commit `339844fa3336b74a51a170b6c2848056931c0311` (2016-12-18). O README liga explicitamente ao artigo Deep CORAL e diz "Deep-CORAL: the source code is in code/D-CORAL.zip". Código em Caffe (camada `CORALLoss`) mais protofiles e logs do Office31 (`code/D-CORAL_Office31.zip`). Considero-o oficial com essa ressalva (não ligado no artigo).
- DomainBed: https://github.com/facebookresearch/DomainBed, commit `b93c22a1cfc3b2428398272c1a116c8de1f4139e` (2024-12-31). README:3 liga ao artigo "In Search of Lost Domain Generalization"; README:22 lista "Deep CORAL (CORAL, Sun and Saenko, 2016)".

## O que faz
Treina a rede com perda de classificação mais uma penalização que é a distância de Frobenius entre as matrizes de covariância das features (ativações de uma camada) de dois domínios. No DomainBed estende-se a N domínios de treino (todos os pares) e soma-se também a diferença das médias.

## De que precisa
- Etiquetas de domínio: sim. No artigo original (adaptação de domínio não supervisionada) precisa de saber o que é fonte (rotulada) e o que é alvo (não rotulado). No DomainBed precisa de um minibatch por domínio de treino (`train.py:146-151`, `train.py:182`, `train.py:208`), logo de etiquetas de ambiente em todo o treino.
- Etiquetas de grupo na validação: não. No DomainBed usa os mesmos critérios de seleção que os restantes (validação nos domínios de treino, leave-one-domain-out, oráculo).
- Dados do alvo: no original, dados NÃO rotulados do domínio alvo durante o treino (é UDA, não DG). No DomainBed não usa o domínio de teste.
- Modelo de referência: não.
- Hiperparâmetros críticos: o peso λ da penalização (no DomainBed `mmd_gamma`, default 1, procura 10^U(-1,1)); a camada onde se aplica (fc8 no artigo, saída do featurizer no DomainBed); o tamanho do batch por domínio (a covariância é estimada no minibatch, d x d).

## Onde falha / limitações
- Alinha a distribuição MARGINAL das features, sem condicionar na classe nem usar etiquetas na penalização. Não ataca correlações espúrias entre feature e etiqueta (concept shift). Evidência: no ColoredMNIST do DomainBed tem 10.1 no ambiente de teste (0.9), igual ao ERM (10.0).
- Reconhecida pelos autores: minimizar só a CORAL pode colapsar as features num ponto; precisa do equilíbrio com a classificação, controlado por λ.
- λ escolhido por heurística ("perdas aproximadamente iguais no fim do treino"); nos logs oficiais varia 4 ordens de grandeza entre shifts (0.0001 a 0.8). Sensível e pouco justificado.
- Covariância completa d x d estimada no minibatch: ruidosa quando d é grande face ao batch (inferência minha, não afirmada no artigo).
- Ganho pequeno sobre ERM no DomainBed: média 67.2 vs 67.0 (validação nos domínios de treino).
- Artigo original é só UDA com um par fonte/alvo; não discute generalização para domínios não vistos.

## Relação com o Fishr-EI
Parecido: tal como o Fishr, penaliza diferenças de estatísticas de segunda ordem entre ambientes e precisa de etiquetas de ambiente; um "CORAL-EI" seria inferir a divisão que maximiza a diferença de covariâncias de features. Diferente: o CORAL usa covariância completa de features (marginal, sem etiqueta, mais média no DomainBed), enquanto o Fishr usa a variância diagonal de gradientes por exemplo, que dependem da etiqueta via (softmax - y), e por isso captam variação no risco e não só na distribuição de entrada.

## Linha para o slide de literatura
Deep CORAL: alinha covariâncias de features entre domínios; segunda ordem como o Fishr, mas marginal e exige etiquetas de domínio.

## Evidência
Artigo Deep CORAL (arXiv 1607.01719; páginas na numeração impressa):
- CORAL original era transformação linear | Abstract, p. 1 | "aligns the second-order statistics of the source and target distributions with a linear transformation" (citação de 14 palavras)
- Limitação do CORAL original que motiva o Deep CORAL | Sec. 1 | "it relies on a linear transformation and is not end-to-end"
- Alvo sem etiquetas (cenário UDA) | Abstract, p. 1 | "the target domain is unlabeled"
- Idem | Sec. 3, p. 3 | "there are no labelled training data in the target domain"
- Definição da perda | Sec. 3.1, p. 3 | "the distance between the second-order statistics (covariances) of the source and target features"
- Norma usada | Sec. 3.1, p. 3 | "denotes the squared matrix Frobenius norm" (fator 1/(4d²) só na Eq. 1)
- Camada onde se aplica | Fig. 1, p. 3 | "here we apply the CORAL loss to the fc8 layer of AlexNet"
- Extensão a outras camadas só sugerida | Fig. 1, p. 3 | "Integrating it to other layers or network architectures should be straightforward."
- Colapso se só se minimizar a CORAL | Sec. 3.2, p. 4 | "minimizing the CORAL loss alone might lead to degenerated features"
- Escolha de λ | Sec. 4, p. 5 | "the classification loss and CORAL loss are roughly the same"
- Valores numéricos de λ no artigo | NÃO CONFIRMADO (o artigo não os reporta; só aparecem nos logs do repo)
- Batch | Sec. 4, p. 5 | "we set the batch size to 128"
- LR de fc8 | Sec. 4, p. 5 | "The learning rate of f c8 is set to 10 times the other layers"
- Protocolo: um par fonte/alvo | Sec. 4 | "taking one domain as the source and another as the target"
- Resultado | Sec. 4, p. 5 | "In three 3 out of 6 shifts, it achieves the highest accuracy" (média 72.1 na Tab. 1)

DomainBed (arXiv 2007.01434):
- Descrição do CORAL no DomainBed | Sec. 4.2, p. 6 | "CORAL [Sun and Saenko, 2016] matches the mean and covariance of feature distributions."
- Pressuposto de vários domínios de treino | Sec. 2, p. 3 | "training datasets from multiple domains (or environments) are available to train our predictor"
- Mensagem principal | Abstract, p. 1 | "when carefully implemented, empirical risk minimization shows state-of-the-art performance across all datasets"
- Média com validação nos domínios de treino | Tab. 4, p. 8 | "CORAL 51.7 ± 0.1 98.1 ± 0.1 77.7 ± 0.5 86.0 ± 0.2 68.6 ± 0.4 46.4 ± 0.8 41.8 ± 0.2 67.2" vs ERM 67.0
- ColoredMNIST por ambiente (0.1, 0.2, 0.9) | App. B.1, p. 17 | "CORAL 71.8 ± 0.4 73.3 ± 0.2 10.1 ± 0.1" (ERM: "72.7 ± 0.2 73.2 ± 0.3 10.0 ± 0.0")
- Hiperparâmetro | Tab. 8, p. 26 | "MMD gamma 1 10Uniform(−1,1)" (tabela não tem linha própria para CORAL; o código partilha `mmd_gamma`)

## Código vs artigo
Repo VisionLearningGroup/CORAL (Caffe), ficheiros dentro dos zips:
- `D-CORAL/coral_loss_layer.cpp:68`: perda = dot/(4·d·d), coincide com a Eq. 1. Covariância com normalização n-1 e centragem (linhas 44-62), coincide.
- `D-CORAL/coral_loss_layer.cpp:18` e `:47-48,58-59`: usa `num` da fonte (`bottom[0]`) também para normalizar a covariância do alvo; só é correto se os batches de fonte e alvo tiverem o mesmo tamanho (o comentário das linhas 13-14 sugere o contrário). No protofile ambos são 128 (`a_w_trainval_coral_fc8_loss_0.8_full_source.prototxt:19` e `:43`), por isso sem efeito na prática.
- λ por shift (não reportado no artigo), dos nomes dos logs e do `a_w_trainval...prototxt:910` (`loss_weight: 0.8`): A→W 0.8, A→D 0.05, D→A 0.001, W→A 0.0007, D→W 0.0001, W→D 0.0001.
- `a_w_trainval...prototxt:850,855`: lr_mult 10 (pesos) e 20 (bias) em fc8; o artigo só diz 10x.
- `a_w_solver...prototxt:5-13`: base_lr 0.001, step a cada 500, max_iter 2000, momentum 0.9, weight decay 5e-4; o artigo não indica schedule nem número de iterações (NÃO CONFIRMADO no artigo).
- `a_w_trainval...prototxt:76` e `a_w_solver...prototxt:2-3`: o alvo completo é avaliado a cada 50 iterações durante o treino; os logs registam acurácia no alvo ao longo do treino (monitorização com etiquetas do alvo, não usada na perda).

DomainBed (`domainbed/algorithms.py`, `domainbed/hparams_registry.py`):
- `algorithms.py:1061-1068`: `CORAL` é `AbstractMMD` com `gaussian=False` (kernel "mean_cov").
- `algorithms.py:1018-1021`: penalização = diferença de MÉDIAS + diferença de covariâncias; o Deep CORAL só tem covariâncias.
- `algorithms.py:1019`: `.pow(2).mean()` normaliza por d², não por 4d² (escala 4x maior para o mesmo λ).
- `algorithms.py:1028,1035`: aplicada à saída do featurizer (penúltima camada; 128-d no MNIST_CNN, `networks.py:172`; 2048-d na ResNet-50, `networks.py:117`), não aos logits (fc8 no artigo).
- `algorithms.py:1032-1039`: média sobre todos os pares de domínios de treino; o artigo tem um só par fonte/alvo.
- `algorithms.py:1033`: classificação em todos os domínios (todos rotulados); no artigo só a fonte é rotulada.
- `hparams_registry.py:100-101`: `mmd_gamma` default 1, procura 10^U(-1,1); o artigo usa a heurística de perdas iguais.
