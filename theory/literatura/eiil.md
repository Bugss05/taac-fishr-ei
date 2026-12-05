# EIIL (Environment Inference for Invariant Learning)

- **Referência completa:** Elliot Creager, Jörn-Henrik Jacobsen, Richard Zemel. "Environment Inference for Invariant Learning". ICML 2021 (PMLR 139). arXiv: https://arxiv.org/abs/2010.07249
- **Repo oficial:** https://github.com/ecreager/eiil, commit `0e9daed7198ea7206b9cd673982b6f2823f28a2f` (10 jun 2021). Confirmado como oficial: o README.md:2 diz "This code accompanies the paper [Environment Inference for Invariant Learning]" e agradece aos coautores (README.md:4). O repo só tem código para o SEM sintético e o Colored MNIST; **não há código para Waterbirds, CivilComments nem Adult**.
- **Nota de método:** o acesso direto a arxiv.org/PMLR por curl foi bloqueado pelo proxy; o texto do artigo foi lido pelo WebFetch (PDF do arXiv) e cada citação abaixo foi confirmada numa segunda passagem como "exata". O texto extraído não tem números de página, por isso as referências são por secção/tabela/figura.

## O que faz
Duas fases: (1) Environment Inference (EI): com um modelo de referência fixo (tipicamente ERM), otimiza atribuições suaves q(e|x_i,y_i) a 2 ambientes que **maximizam a penalização IRMv1**; (2) treina um método invariante (IRM, ou GroupDRO) de raiz com os ambientes inferidos.

## De que precisa
- **Etiquetas de ambiente no treino:** não.
- **Modelo de referência:** sim, e é a peça crítica. ERM no CMNIST; no Waterbirds um ERM treinado só 1 época (modelos "não totalmente treinados" funcionaram melhor).
- **Etiquetas de grupo na validação:** depende do dataset. No CivilComments todos os métodos usam a worst-group accuracy de validação para afinar. No CMNIST não há validação: reporta-se a última iteração (opt_utils.py:165) e os hiperparâmetros são os do IRM reaproveitados. Como foram escolhidos originalmente: NÃO CONFIRMADO.
- **Hiperparâmetros críticos:** passos e lr da otimização de q (CMNIST: Adam, lr 0.001, 10 000 passos); número de passos do invariante (o EIIL é "somewhat sensitive to the number of steps"); peso e annealing da penalização IRM; quão treinado está o modelo de referência.

## Onde falha / limitações
- **Dependência do modelo de referência (reconhecida):** os ambientes inferidos são definidos pelos erros/viés do modelo de referência. O EIIL só ajuda se a referência usar a feature espúria (Apêndice F.1). Com referência ERM não há garantia de violar maximamente o critério de invariância (Sec. 3.2). Os autores deixam em aberto como escolher a referência (Sec. 5.3).
- **Ruído de etiqueta no CMNIST (Sec. 5.3, Fig. 4):** varrem θ_y de 0.00 a 0.45 em passos de 0.05 (só confirmado no código: exps/cmnist_label_noise_sweep.sh:1-10; o texto não lista a grelha). Há três regimes:
  - θ_y > .2: EIIL iguala ou supera o IRM com ambientes reais (no default θ_y = 0.25: EIIL 68.4 ± 2.7 vs IRM 65.5 ± 2.3 vs ERM 13.8 ± 0.6 de teste, Tabela 2).
  - .1 < θ_y < .2: EIIL pior que o IRM mas melhor que o ERM.
  - θ_y < .1: o ERM funciona bem e o EIIL falha.
  - Mecanismo dado pelos autores: com ruído alto o ERM aprende a cor (espúria) e o EI separa bem; com ruído baixo o ERM aprende a forma e o EI separa pelos sítios errados. Com uma referência só-cor (Φ_Color) o EIIL funciona em todos os θ_y (Tabela 8: 68.0 ± 1.2 de teste em θ_y = 0.25).
- **Atenção à hipótese do grupo:** o artigo NÃO diz que o EIIL "falha com ruído moderado". Diz que falha com ruído **baixo** (< .1) e que com ruído médio (.1 a .2) fica entre o ERM e o IRM. A hipótese do BRIEF deve ser reformulada assim, ou então mostrada com experiências próprias.
- **Evidente (não reconhecido no artigo):** a otimização de q não é convexa e o código usa uma única inicialização aleatória de q por corrida (opt_utils.py:61), sem recomeços. O artigo não fala de sensibilidade à inicialização.
- No CMNIST, o classificador de referência é muito confiante e a heurística binned EI equivale a separar erros de acertos (Apêndice F.2). Por isso a partição herda diretamente o padrão de erros da referência.

## Relação com o Fishr-EI
Parecido: o mesmo pipeline em duas fases (inferir 2 ambientes sobre um ERM de referência fixo e depois treinar o método invariante). Diferente: o EIIL maximiza a penalização IRMv1 (primeira ordem: a norma do gradiente médio por ambiente em relação a um escalar), enquanto o Fishr-EI maximiza a diferença de variâncias dos gradientes da última camada (segunda ordem, vetorial), com q binário e alternância em vez de relaxação sigmoide. O Fishr-EI também depende de um ERM de referência, por isso o modo de falha a ruído baixo (ERM que aprende a forma) é um risco a testar diretamente, e não uma vantagem garantida.

## Linha para o slide de literatura
EIIL infere ambientes maximizando a penalização IRMv1 sobre um ERM de referência; falha quando o ERM não usa a feature espúria.

## Evidência
| Afirmação | Secção | Frase exata curta |
|---|---|---|
| Não precisa de partições/ambientes | Resumo | "Our focus is on the more common setting where such partitions are not provided." |
| Usa o viés de um ERM de referência | Sec. 1 | "the bias of an ERM-trained reference model" |
| A referência pode ser um ERM | Sec. 3.1 | "This model could be found using ERM on" |
| Ambientes binários, q como probabilidades | Sec. 3.1 | "In our experiments we consider binary environments and parameterize the q" |
| Objetivo EI: relaxação suave do IRMv1, risco normalizado por N | Sec. 3.1, Eq. 4 | "\tilde{R}^{e}(\Phi, \mathbf{q}) = \frac{1}{N} \sum_{i} \mathbf{q}_{i}(e) \ell(...)" |
| Partição dura amostrada de Bernoulli | Algoritmo 1 | "\hat{\mathbf{q}} \sim Bernoulli(\mathbf{q})" |
| Sem garantia com referência ERM | Sec. 3.2 | "may still find environment partitions that enable effective invariant learning" |
| Dependência da referência (binning) | Sec. 3.3 | "This binning approach highlights the dependence on the reference model," |
| A referência é crucial | Sec. 5, Model selection | "the choice of reference classifier is of crucial importance when deploying EIIL" |
| Hiperparâmetros reaproveitados | Sec. 5, Model selection | "we reuse effective hyperparameters for IRM and GroupDRO found by previous authors" |
| Escolher a referência é um problema em aberto | Sec. 5.3 | "leaves open the question of how to effectively choose a reference model for EIIL in general" |
| Sugestão: validação com o shift esperado | Sec. 5.3 | "validation data that captures the kind of distribution shift we expect" |
| Ruído default do CMNIST | Sec. 5.1 | "flipping y with probability $\theta_y = 0.25$" |
| Ganha ao IRM com ruído alto | Sec. 5.3 | "EIIL generalizes better than IRM with sufficiently high label noise" |
| Generaliza mal com ruído baixo | Sec. 5.3 | "but generalizes poorly under low label noise" |
| Mecanismo, ruído alto | Sec. 5.3 | "This is precisely because ERM learns the color feature under high label noise" |
| Mecanismo, ruído baixo | Sec. 5.3 | "the shape feature under low label noise" |
| Regime médio (.1 < θ_y < .2) | Fig. 4, legenda | "EIIL is worse than IRM but better than ERM" |
| Regime baixo (θ_y < .1) | Fig. 4, legenda | "ERM performs well and EIIL fails" |
| Referência só-cor funciona sempre | Sec. 5.3 | "which does well across all settings of $\theta_y$" |
| Só ajuda se a referência usar o espúrio | Apêndice F.1 | "Environment inference only yields good test-time performance for high values of" (α) |
| Idem, Tabela 7 | Apêndice F.1 | "uses the spurious feature for prediction" |
| Referência confiante no CMNIST | Apêndice F.2 | "the reference classifier predicts with high confidence on the training set" |
| Binned EI = separar erros | Apêndice F.2 | "the binned EI heuristic is equivalent to splitting errors into one environment" |
| Hiperparâmetros EI no CMNIST | Apêndice E | "we use Adam with learning rate 0.001 for 10,000 steps" |
| Sensível ao número de passos | Apêndice E | "the performance of EIIL is somewhat sensitive to the number of steps" |
| Waterbirds: referência ERM de 1 época | Apêndice E | "An ERM model trained for 1 epoch was used as the reference model." |
| Waterbirds: grupos são oráculo | Sec. 5.2 | "group labels should be considered as oracle information" |
| CivilComments: validação com worst-group | Apêndice E | "we allow all methods to evaluate worst-group validation accuracy to tune these hyperparameters" |
| Tabela 2 (θ_y = 0.25, teste): ERM 13.8, IRM 65.5, EIIL 68.4 | Tabela 2 | (valores numéricos, sem frase) |

## Código vs artigo
- **Partição dura:** o artigo amostra q̂ ~ Bernoulli(q) (Algoritmo 1); o código usa um limiar determinístico sigmoid(w) > 0.5 (opt_env/utils/opt_utils.py:86-87).
- **Parametrização de q:** q = sigmoid(w), com w ~ N(0,1) e uma única inicialização por corrida, sem recomeços (opt_utils.py:61, 67, 71). O artigo não fala do sigmoide nem da inicialização.
- **Normalização:** `.mean()` sobre todos os N exemplos (opt_utils.py:67, 71). Coincide com o 1/N da Eq. 4.
- **Objetivo:** maximiza a média das duas penalizações IRMv1 (opt_utils.py:75), com Adam lr 0.001 e 10 000 passos por omissão (opt_utils.py:21-22, 62). Coincide com o Apêndice E.
- **Off-by-one:** `[:n_samples]` com n_samples=-1 descarta o último exemplo de cada ambiente original (opt_utils.py:31-32; também InvariantRiskMinimization/code/colored_mnist/main_optenv.py:28-29). O efeito é desprezável, mas é um bug.
- **Referência ERM no CMNIST:** é treinada só 501 passos full-batch (o mesmo STEPS do IRM), com L2 e lr do IRM (opt_env/irm_cmnist.py:98-119; exps/cmnist_with_specified_label_noise.sh:12). Logo não está treinada até convergir. Que a referência fique sub-treinada no CMNIST: NÃO CONFIRMADO no artigo (só se diz para o Waterbirds).
- **Hiperparâmetros do IRM:** os do repo IRM original (penalty_weight 191257.19, anneal 190, hidden 390, lr 4.9e-4) e 10 restarts (exps/cmnist_with_specified_label_noise.sh:5-12).
- **Sem seleção de modelo:** a accuracy final é a da última iteração; o "teste" é MNIST[50000:] com ruído de cor 0.9 e não há conjunto de validação (opt_utils.py:165; opt_env/utils/env_utils.py:58, 68).
- **Ruído de etiqueta:** o default do script é 0.05 quando não se passa argumento (exps/cmnist_with_specified_label_noise.sh:9); no main_optenv.py está fixo em 0.25 (main_optenv.py:98).
- **Referência só-cor:** ColorBasedClassifier, sem parâmetros e com logit ±0.5 (opt_env/utils/model_utils.py:9-20; flag em irm_cmnist.py:57-58).
- **Para correr:** exige GPU CUDA (irm_cmnist.py:176; `.cuda()` em opt_utils.py:44), torch 1.6.0 e torchvision 0.7.0 (requirements.txt), e um caminho de resultados de cluster hard-coded (exps/cmnist_with_specified_label_noise.sh:13).
- **Âmbito:** não há código para Waterbirds, CivilComments nem Adult no repo.
