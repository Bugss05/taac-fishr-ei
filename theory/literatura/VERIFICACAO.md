# Verificação das notas de literatura (EIIL, JTT, LfF, ZIN, Fishr, CORAL)

Método: artigos lidos por WebFetch (PDF arXiv: EIIL 2010.07249v5, ZIN 2203.05818v2, JTT 2107.09044, LfF 2007.02561v2, Fishr 2109.02934v3, DomainBed 2007.01434, Deep CORAL 1607.01719). Código lido nos clones: ecreager/eiil `0e9daed`, anniesch/jtt `1de6cc5`, alinlab/LfF `e66796e`, alexrame/fishr `7b8fdf1`, linyongver/ZIN_official `dc94092` (/tmp/zin_repo), facebookresearch/DomainBed `b93c22a` (/tmp/coral_src/DomainBed). Números de página não são verificáveis com o WebFetch (não mostra quebras de página): todas as referências "p. X" ficam NÃO VERIFICÁVEL, as secções/tabelas foram confirmadas.

## Resumo: correções que mudam o que se diz num slide

1. **ZIN, Corolário 1:** o artigo NÃO cita o EIIL como caso ρ(Z) = h(X,Y). Cita-o como caso **h(Index(X,Y))** (pesos independentes por exemplo), numa frase imediatamente ANTES do bloco do corolário (Sec. 5.3) e na Sec. 5.1. Além disso, o corolário é sobre a informação disponível para ρ (se Z permite recuperar Y ou (X,Y) de forma injetiva), não sobre a partição binária escolhida. A conclusão "o ZIN não dá garantia ao Fishr-EI" mantém-se; a frase "cai no caso h(X,Y)" não.
2. **ZIN/EIIL, "bug" do sweep de ruído:** FALSO para o repo oficial do EIIL. Em ecreager/eiil, `exps/cmnist_with_specified_label_noise.sh` passa `--label_noise $LABEL_NOISE` a todos os comandos (linhas 25, 37, 49, 62, 76, 89) e separa `results_dir` por nível (linhas 15-16). O bug só existe na cópia modificada dentro do ZIN_official (`/tmp/zin_repo/eiil/exps/cmnist_with_specified_label_noise.sh`, sem `--label_noise`, N_RESTARTS=3). Não dizer que a Fig. 4 do EIIL pode estar errada; usar a pasta do repo oficial.
3. **CORAL no ColoredMNIST (10.1 vs 10.0):** números certos, mas não provam nada sobre o CORAL: com validação nos domínios de treino quase todos dão ~10 (IRM 10.1, GroupDRO 10.0, MMD 10.5, App. B.1). Evidência informativa: com seleção oráculo, CORAL 29.4 ± 1.3 vs ERM 30.0 ± 0.3 vs IRM 65.2 ± 0.8 no ambiente 0.9.
4. **Fishr-EI, termo de 1.ª ordem:** a identidade mean_{i∈e} h_i = v_e + (ḡ_e − ḡ)² está certa (com v_e normalizado por 1/n_e). Mas a diferença entre ambientes é h̄_1 − h̄_2 = (v_1 − v_2) + ((n_2 − n_1)/N)(ḡ_1 − ḡ_2)²: o termo de médias **anula-se em partições equilibradas** e só entra pelo desequilíbrio. Não dizer que o objetivo "inclui um termo tipo IRM/EIIL" sem esta ressalva.
5. **EIIL, hipótese do grupo:** confirmado que falha com ruído **baixo** (θ_y < .1), fica entre ERM e IRM com ruído médio (.1 < θ_y < .2) e iguala ou supera o IRM com θ_y > .2. A frase do slide em eiil_noise_claim.md diz "Só iguala o IRM": deve ser "iguala ou supera".
6. **EIIL, hiperparâmetros:** não são exatamente os do IRM original. O EIIL usa penalty_weight 191257.19; o IRM original usa 91257.19 (os restantes coincidem). E "somewhat sensitive to the number of steps" está no parágrafo do Adult-Confounded (App. E), não no CMNIST.
7. **ZIN, linha do slide:** "sem partição, a invariância não é identificável" é forte demais; o artigo diz impossível "without further inductive biases or additional information" (Abstract).
8. **JTT 62.5 vs 86.7:** confirmado, mas "sem grupos na validação" significa hiperparâmetros escolhidos pela exatidão média de validação (Tabela 7), não ausência de validação.

Tudo o resto que vai para slides (Fishr Tabela 3, bug da vírgula, Tabela 2 do EIIL, Tabela 1 do ZIN, JTT Tabela 1/2, LfF Tabela 2) está CONFIRMADO.

---

## EIIL (eiil.md, eiil_noise_claim.md)

| Afirmação | Estado | Fonte exata | Correção |
|---|---|---|---|
| Linha do slide: infere ambientes maximizando IRMv1 sobre ERM de referência; falha quando o ERM não usa a feature espúria | CONFIRMADA | Sec. 5.3 "ERM learns the color feature under high label noise, and the shape feature under low label noise"; App. F.1 (α); opt_utils.py:61-75 | |
| Não precisa de etiquetas de ambiente | CONFIRMADA | Abstract | |
| Waterbirds: referência ERM de 1 época | CONFIRMADA | App. E "An ERM model trained for 1 epoch was used as the reference model." | |
| CivilComments: todos os métodos afinam com worst-group de validação | CONFIRMADA | App. E "we allow all methods to evaluate worst-group validation accuracy" | |
| Hiperparâmetros do IRM "reaproveitados" / "os do repo IRM original" | CORRIGIR | exps/cmnist_with_specified_label_noise.sh:11 (191257.18613115903) vs IRM original reproduce_paper_results.sh (91257.18613115903) | O peso da penalização é ~2.1x o do IRM original; hidden 390, L2, lr, anneal 190, 501 passos coincidem. A frase do artigo ("we reuse effective hyperparameters...") está confirmada (Sec. 5, Model selection). |
| Inner loop EI: Adam lr 0.001, 10 000 passos | CONFIRMADA | App. E (CMNIST); opt_utils.py:21-22, 62 | |
| "somewhat sensitive to the number of steps" | CORRIGIR (contexto) | App. E, parágrafo Adult-Confounded | Refere-se ao nº de passos com a penalização IRMv1 aplicada no Adult, não ao CMNIST. |
| Regime alto θ_y > .2: iguala ou supera IRM | CONFIRMADA | Fig. 4, legenda "EIIL matches or exceeds the test performance of IRM"; Sec. 5.3 | |
| Regime médio .1 < θ_y < .2: pior que IRM, melhor que ERM | CONFIRMADA | Fig. 4, legenda "Under medium label noise (.1 < θy < .2), EIIL is worse than IRM but better than ERM." | |
| Regime baixo θ_y < .1: ERM funciona, EIIL falha | CONFIRMADA | Fig. 4, legenda "ERM performs well and EIIL fails" | |
| Tabela 2 (θ_y = 0.25), teste: ERM 13.8 ± 0.6, IRM 65.5 ± 2.3, EIIL 68.4 ± 2.7 | CONFIRMADA | Tabela 2 (treino: 86.3, 71.1, 73.7) | |
| Tabela 8, referência só-cor: 68.0 ± 1.2 teste | CONFIRMADA | Tabela 8 (treino 75.9 ± 0.4) | |
| Referência só-cor funciona em todos os θ_y | CONFIRMADA | Sec. 5.3 "which does well across all settings of θy" (frase lida pelo agente; o fetch confirmou o início da frase) | |
| Grelha 0.00 a 0.45; figura mostra 0.00 a 0.35 | CONFIRMADA (código) | exps/cmnist_label_noise_sweep.sh:1-10; notebooks/plot_cmnist_label_noise_sweep.ipynb (remove 0.4 e 0.45, "less interesting to look at super high noise case") | |
| Frase de slide "Só iguala o IRM com θy > 0.2" | CORRIGIR | Fig. 4, legenda | "iguala ou supera o IRM com θy > 0.2" |
| Binned EI = separar erros; referência muito confiante | CONFIRMADA | Apêndice imediatamente antes de F.3 (F.2): "the binned EI heuristic is equivalent to splitting errors into one environment and correct predictions into the other" | |
| App. F.1: só ajuda para α alto (referência usa o espúrio) | CONFIRMADA | App. F.1 | |
| Partição dura por limiar sigmoid > .5 (não Bernoulli) | CONFIRMADA | opt_utils.py:86-87 | |
| q = sigmoid(w), w ~ N(0,1), uma inicialização | CONFIRMADA | opt_utils.py:61, 67, 71 | |
| Off-by-one `[:n_samples]` com -1 | CONFIRMADA | opt_utils.py:31-32; InvariantRiskMinimization/code/colored_mnist/main_optenv.py:28-29 | |
| Última iteração, sem validação | CONFIRMADA | opt_utils.py:164-166 (o agente diz :165) | linha 166 |
| main_optenv.py ruído fixo 0.25 | CONFIRMADA | main_optenv.py:98 | |
| Default do script 0.05; irm_cmnist default 0.25 | CONFIRMADA | cmnist_with_specified_label_noise.sh:9; opt_env/irm_cmnist.py:169 | |
| ruído aplicado via flags | CONFIRMADA | opt_env/utils/env_utils.py:36-37 | |
| torch 1.6.0 / torchvision 0.7.0, CUDA obrigatório | CONFIRMADA | requirements.txt; irm_cmnist.py:60-61, opt_utils.py:44 | |
| Página da Fig. 4 (~p. 8) | NÃO VERIFICÁVEL | | |

## JTT (jtt.md)

| Afirmação | Estado | Fonte exata | Correção |
|---|---|---|---|
| Linha do slide: treina ERM, recolhe erros, sobreamostra; sem grupos no treino, precisa de grupos na validação | CONFIRMADA | Abstract; Alg. 1; Sec. 5.4 | |
| Waterbirds 86.7 vs 62.5; CelebA 81.1 vs 40.6 | CONFIRMADA, com precisão | Tabela 7, Sec. 5.4 "worst-group test accuracies on Waterbirds and CelebA plummet" | "sem grupos" = afinado pela exatidão MÉDIA de validação (ainda usa um conjunto de validação rotulado). |
| Tabela 1: ERM 97.3/72.6, JTT 93.3/86.7, GroupDRO 93.5/91.4 (WB); ERM 95.6/47.2, JTT 88.0/81.1, GroupDRO 92.9/88.9 (CelebA) | CONFIRMADA | Tabela 1 | |
| Precisão de E 2.2% a 19.1%, recall 67.1% a 96.9% | CONFIRMADA | Tabela 2 (WB 87.5/19.1, CelebA 94.7/9.4, MNLI 67.1/2.2, CC 96.9/7.8) | |
| T e λ_up: 60/100, 1/50, 2/6, 2/6 | CONFIRMADA | App. A | |
| Fator efetivo λ_up + 1 | CONFIRMADA | run_expt.py:97-101 | |
| Grelha λ_up fixa [20, 50, 100] | CONFIRMADA | generate_downstream.py:88 | |
| E vem do CSV da época de treino | CONFIRMADA | process_training.py:31-33 | |

## LfF (lff.md)

| Afirmação | Estado | Fonte exata | Correção |
|---|---|---|---|
| Linha do slide: modelo enviesado (GCE) aponta exemplos difíceis; repesa-os, sem etiquetas | CONFIRMADA | Sec. 3; Sec. 1 | |
| CMNIST 95% alinhado: Vanilla 77.63, LfF 85.39 | CONFIRMADA (tabela mal extraída, valores legíveis) | Tabela 2 (também 98/99/99.5%: 62.29/80.48, 50.34/74.01, 35.34/63.39) | |
| Ablação CE em vez de GCE não ajuda | CONFIRMADA | Sec. 4 "using the CE-trained model to compute relative difficulty does not help" | |
| Pressupõe exemplos bias-conflicting | CONFIRMADA | Sec. 5 | |
| Comparável ao Group DRO; HeavyMakeup | CONFIRMADA | Sec. 4.2 | |
| q = 0.7, EMA 0.7, Adam, 100/200/50/90 épocas | CONFIRMADA | App. C | |
| Sem validação descrita; CelebA val oficial usado como teste | CONFIRMADA | App. A.2 | |
| CMNIST do LfF sem ruído de etiqueta | CONFIRMADA (código) | make_dataset.py:100-152 (etiqueta = dígito, só a cor é sorteada) | |
| Normalização por classe; GCE com fator q extra | CONFIRMADA | train.py:203-222; module/loss.py:20, 24 | |
| "ruído de etiqueta = mesmo problema do EIIL" | NÃO VERIFICÁVEL (inferência do agente) | | Apresentar como hipótese, não como facto. |

## ZIN (zin.md)

| Afirmação | Estado | Fonte exata | Correção |
|---|---|---|---|
| Linha do slide: sem partição a invariância não é identificável | CORRIGIR | Abstract "fundamentally impossible without further inductive biases or additional information" | "Só com P(X,Y), a invariância não é identificável sem viés indutivo ou informação extra; o ZIN usa informação auxiliar Z." |
| Teorema 1 (Sec. 4, "Impossibility Result") | CONFIRMADA, com precisão | Sec. 4 | As features alternativas satisfazem X_v' ≠ X_v e X_v' ∩ X_s ≠ ∅ (a "invariante" alternativa contém parte da espúria) e geram o mesmo P(X,Y). |
| Corolário 1: ρ(Z) = h(Y), h(X,Y), h(Index(X,Y)), h injetiva, violam a Cond. 1 | CONFIRMADA | Sec. 5.3 "Necessary Conditions for Identifiability" | |
| EIIL é instância do caso h(X,Y) / "cai neste caso" | CORRIGIR | Sec. 5.3, frase antes do corolário: "As h(Index(X,Y)) can be treated as ... this case includes EIIL [10] as an instance."; Sec. 5.1 "Assigning independent weights to each data sample, which is adopted in EIIL [10]," | É o caso **h(Index(X,Y))**. O corolário fala da riqueza de Z (se ρ(Z) consegue codificar Y ou (X,Y) injetivamente), não da partição escolhida. Para o Fishr-EI: a mesma situação (Z efetivamente = índice/(x,y)), logo sem garantia ZIN; isso não prova que falhe. |
| Tabela 1, MCOLOR teste: EIIL 17.8, ERM 80.1, IRM 84.7 | CONFIRMADA | Tabela 1 (treino 74.0, 86.3, 84.9) | |
| "This is due to the inductive bias of EIIL" | CONFIRMADA | Sec. 4: "...and it indeed relies on the digit shape." | |
| Tabela 2 temporal (0.999,0.7), 0.9: EIIL 38.41/16.80, ZIN 87.50/85.36, ERM 75.37/57.31, IRM 87.57/85.47 | CONFIRMADA | Tabela 2 | |
| Z não pode ser pai nem filho de Y | CONFIRMADA | Sec. 5.4 | |
| Condições fortes; estágio 1 sem garantia; sem garantia não linear | CONFIRMADA | Sec. 5.3; Sec. 6.2; Sec. 7 | |
| Bug: LABEL_NOISE nunca passado no sweep do EIIL; default em irm_cmnist.py:196 | CORRIGIR | Só em /tmp/zin_repo/eiil/exps/cmnist_with_specified_label_noise.sh (cópia do ZIN, sem `--label_noise`). O repo oficial ecreager/eiil passa `--label_noise $LABEL_NOISE` (linhas 25, 37, 49, 62, 76, 89) e separa results_dir (15-16); default em irm_cmnist.py:169 | O bug é da cópia do ZIN, não do EIIL. Os logs do notebook oficial mostram label_noise=0.15, 0.2, 0.3, 0.4 em pastas distintas. |
| Código MCOLOR em `eiil/opt_env/irm_mcolor.py` | CONFIRMADA, com precisão | /tmp/zin_repo/eiil/opt_env/irm_mcolor.py, eiil/exps/mcolor.sh | Existe só no ZIN_official, não no ecreager/eiil. |
| hidden 16 por omissão; lr de ρ 0.001 fixa; normalização de Z escalar; perda /(1+λ) | CONFIRMADA | main.py:30-31; infer_irmv1.py:18, 22; main.py:102-103 | |
| EIIL do framework ZIN usa pesos randn e Adam 0.001 | CONFIRMADA | algorithms/eiil.py:7-8 | |
| Páginas (p. 5, p. 7...) | NÃO VERIFICÁVEL | | |

## Fishr (fishr.md)

| Afirmação | Estado | Fonte exata | Correção |
|---|---|---|---|
| Linha do slide: alinha variância diagonal dos gradientes por exemplo da última camada; exige ambientes | CONFIRMADA, com precisão | Sec. 3.1; Sec. 4.2.2 "We systematically apply Fishr only in the classifier" | "Última camada" vale para o DomainBed e o repo; a Tabela 3 também testa θ e φ. |
| Tabela 3: ERM 14.0, IRM 65.6, V-REx 67.2, Fishr θ 71.2 ± 1.1, ω 69.5 ± 1.0, φ 73.8 ± 1.0 (teste) | CONFIRMADA | Tabela 3, legenda "All methods use hyperparameters optimized for IRM." (treino θ 69.6, ω 71.0, φ 65.6) | |
| Repo só implementa ω; README reporta 69.5 | CONFIRMADA | train_coloredmnist.py:133, 173; README.md | |
| Bug da vírgula no argparse | CONFIRMADA | train_coloredmnist.py:38 (falta vírgula após 'fishr_offdiagonal'); testado: choices = [..., 'fishr_offdiagonalfishr_notcentered'], as duas variantes dão "invalid choice" | |
| README troca as descrições das variantes | CONFIRMADA | README.md:78-79 vs train_coloredmnist.py:38-39, 186-190 | |
| Warmup 190, λ = 91257.186 | CONFIRMADA | Sec. 4.1 "low until epoch 190 and then jumps to a large value"; App. C.1; train_coloredmnist.py:52-53 | |
| Peso 1.0 antes do warmup no CMNIST; divisão por λ depois | CONFIRMADA | train_coloredmnist.py:275-279 | |
| DomainBed: peso 0 antes, reset do Adam, λ ~ 10^U(1,4), warmup U(0,5000), γ U(0.9,0.99) | CONFIRMADA | domainbed/algorithms.py:1213-1219; hparams_registry.py:100-102 | |
| Centrar ou não, quase igual | CONFIRMADA | App. C.2.4 | |
| Inferência de partições só como nota (EIIL) | CONFIRMADA | Sec. 2 "As a side note, these partitions may be inferred if not provided (Creager et al., 2021)." | |
| DomainBed CMNIST: Oracle 68.8 vs Training 52.0 (Fishr), ERM 51.5 | CONFIRMADA | README.md:153, 156 | São médias dos 3 ambientes de teste, das corridas dos autores do Fishr (o DomainBed reporta ERM 52.0). |
| mean_{i∈e} h_i = v_e + (ḡ_e − ḡ)² | CONFIRMADA (ver prova) | | Exata com v_e normalizado por 1/n_e (como no código, train_coloredmnist.py:192); com 1/(n_e−1) (Eq. 2) o 1.º termo é ((n_e−1)/n_e)v_e. |
| "o objetivo do Fishr-EI inclui um termo de diferença de médias (1.ª ordem)" | CORRIGIR (ressalva) | prova abaixo | O termo entra só via desequilíbrio: h̄_1 − h̄_2 = (v_1 − v_2) + ((n_2 − n_1)/N)(ḡ_1 − ḡ_2)². Em partições equilibradas anula-se. |
| ‖(2/N)Σ q_i h~_i‖² = (2n_1n_2/N²)²‖h̄_1 − h̄_2‖²; equilibrado = ‖v_1 − v_2‖²/4 | CONFIRMADA | prova abaixo; verificado numericamente | |

**Prova (3 linhas).** (1) Para i ∈ e: (g_i − ḡ)² = (g_i − ḡ_e)² + 2(g_i − ḡ_e)(ḡ_e − ḡ) + (ḡ_e − ḡ)², coordenada a coordenada. (2) Fazendo a média em i ∈ e, o termo cruzado anula-se porque mean_{i∈e}(g_i − ḡ_e) = 0, logo mean_{i∈e} h_i = (1/n_e)Σ_{i∈e}(g_i − ḡ_e)² + (ḡ_e − ḡ)² = v_e + (ḡ_e − ḡ)². (3) Como ḡ_1 − ḡ = (n_2/N)(ḡ_1 − ḡ_2) e ḡ_2 − ḡ = −(n_1/N)(ḡ_1 − ḡ_2), vem h̄_1 − h̄_2 = (v_1 − v_2) + ((n_2² − n_1²)/N²)(ḡ_1 − ḡ_2)² = (v_1 − v_2) + ((n_2 − n_1)/N)(ḡ_1 − ḡ_2)², que é nulo no termo de médias quando n_1 = n_2.

## CORAL (coral.md)

| Afirmação | Estado | Fonte exata | Correção |
|---|---|---|---|
| Linha do slide: alinha covariâncias de features; 2.ª ordem como o Fishr, mas marginal e exige etiquetas de domínio | CONFIRMADA | Deep CORAL Sec. 3.1 "the distance between the second-order statistics (covariances) of the source and target features"; DomainBed Sec. 4.2 "matches the mean and covariance of feature distributions" | No DomainBed também alinha médias (algorithms.py:1018-1021). |
| ColoredMNIST DomainBed, ambiente 0.9: CORAL 10.1 ± 0.1 vs ERM 10.0 ± 0.0 | CONFIRMADA, mas CORRIGIR o uso | App. B.1, validação nos domínios de treino | Não serve como evidência contra o CORAL: com esta seleção IRM 10.1, GroupDRO 10.0, MMD 10.5. Usar oráculo: CORAL 29.4 ± 1.3, ERM 30.0 ± 0.3, IRM 65.2 ± 0.8 (App. B.1). |
| Médias Tabela 4: CORAL 67.2 vs ERM 67.0; CMNIST 51.7 vs 52.0 | CONFIRMADA | Tabela 4 (training-domain) | |
| Colapso se só se minimizar CORAL; λ por heurística; fc8; média 72.1 | CONFIRMADA | Deep CORAL Sec. 3.2, Sec. 4, Fig. 1, Tabela 1 | |
| CORAL = AbstractMMD gaussian=False; média + covariância; .mean() por d² | CONFIRMADA | DomainBed algorithms.py:1018-1021, 1061-1068 | |
| mmd_gamma default 1, 10^U(−1,1) | CONFIRMADA | hparams_registry.py:101 | |
