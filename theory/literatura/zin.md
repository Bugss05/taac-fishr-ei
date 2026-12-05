# ZIN

- **Referência completa:** Yong Lin, Shengyu Zhu, Lu Tan, Peng Cui. "ZIN: When and How to Learn Invariance Without Environment Partition?". NeurIPS 2022 (Advances in Neural Information Processing Systems 35). arXiv: https://arxiv.org/abs/2203.05818 (v2, 11/10/2022). Proceedings: https://proceedings.neurips.cc/paper_files/paper/2022/hash/9b77f07301b1ef1fe810aae96c12cb7b-Abstract.html
- **Repo oficial:** https://github.com/linyongver/ZIN_official, commit `dc94092ba13d6180df166a1db0d3a9ce6d7744ad` (03/12/2022). É dos autores: o link está no abstract (p. 1, "Codes are available at https://github.com/linyongver/ZIN_official") e o README tem o contacto do Yong Lin.
- **Páginas:** as indicadas são do PDF camera-ready da NeurIPS. Os números das tabelas vêm do arXiv v2.

## O que faz
Primeiro prova que, só com P(X,Y) agregado de vários ambientes, as features invariantes não são identificáveis. Depois propõe o ZIN: um min-max que aprende ao mesmo tempo uma partição suave de ambientes ρ(Z), com Z uma variável auxiliar observada, e uma representação invariante com penalização IRM. Dá condições necessárias e suficientes sobre Z.

## De que precisa
- **Etiquetas de ambiente:** não. Em vez delas, precisa de **informação auxiliar Z** em cada exemplo de treino (índice temporal, localização, ano de construção, atributos do CelebA).
- **Condições sobre Z (o ponto central):**
  - *Condição 1 (Invariance Preserving):* H(Y|X_v, ρ(Z)) = H(Y|X_v) para qualquer ρ. Ou seja, Z não pode trazer informação sobre Y além da que X_v já dá.
  - *Condição 2 (Non-invariance Distinguishing):* para cada feature espúria existe um ρ(Z) que reduz H(Y|X_s^k) pelo menos de C > 0.
  - As duas são necessárias (Prop. 1 e 2, a 2 com a Assumption 4) e, com as Assumptions 1 a 3, suficientes (Teorema 2).
  - Consequência: Z não pode ser pai nem filho de Y.
- **Etiquetas de grupo na validação:** o artigo não as exige explicitamente (NÃO CONFIRMADO como é feita a seleção de modelos). O código só faz seleção por validação quando existe `val_batch_num` (main.py:130-142); nos outros casos reporta o último passo.
- **Modelo de referência:** não há um ERM pré-treinado fixo. No estágio 1, ρ é otimizado por subida de gradiente na penalização enquanto o classificador treina em ERM (Ap. C). Na prática, ρ "vê" um ERM em evolução.
- **Hiperparâmetros críticos:** K (número de ambientes, por omissão 2), λ (`penalty_weight`, entre 10 e 10^4 nos comandos do README), `penalty_anneal_iters` (que é também a duração da inferência de ambientes), a escolha de Z e a lr de ρ (0.001, fixa no código).

## Onde falha / limitações
- Não há garantia teórica com extratores de features não lineares gerais; o Teorema 2 só cobre máscaras de features (Sec. 7).
- As Condições 1 e 2 são fortes, e os próprios autores o admitem (Sec. 5.3). Se Z tiver informação sobre Y, o método perde a garantia. No Landcover, as variáveis climáticas violam as condições (Sec. 6.2).
- Depende de existir e de se escolher bem um Z auxiliar. Em CMNIST, ou em datasets sem metadados, não há Z natural.
- O estágio 1 (inferência) não tem garantia ("the first stage may not be guaranteed", Sec. 6.2).
- Herda as fragilidades do IRMv1 (overfitting com modelos grandes; README: backbone ResNet-18 congelado no CelebA).

## Resultado teórico chave para o Fishr-EI (leitura crítica)
1. **Teorema 1 (Sec. 4, p. 5):** para qualquer P(X,Y) com P(X_s,Y) ≠ 0, existem X_v', X_s' diferentes dos verdadeiros que geram exatamente o mesmo P(X,Y). Logo, nenhum método que use só (X,Y), sem índice de ambiente, distingue invariante de espúrio sem um viés indutivo.
2. **Exemplo construtivo (Sec. 4, Eq. 2 a 4; MCOLOR):** dois processos com a mesma distribuição de (X1, X2, Y), um com X1 invariante e outro com X2 invariante. No MCOLOR (a cor é invariante e a forma do dígito é espúria), o EIIL desce para 17.8% de teste, contra 80.1% do ERM e 84.7% do IRM com partição verdadeira (Tabela 1, p. 5).
3. **Corolário 1 (Sec. 5.3, p. 7):** a Condição 1 é violada quando ρ(Z) = h(Y), h(X,Y) ou h(Index(X,Y)), com h injetiva. Atribuir pesos independentes a cada exemplo, como faz o EIIL, cai neste caso (Sec. 5.1, p. 6).

**Implicação honesta para o Fishr-EI:** o Fishr-EI escolhe q_i ∈ {0,1} por exemplo, a partir de gradientes de um ERM de referência, e esses gradientes são função de (x_i, y_i). Pertence portanto à mesma classe que o Corolário 1 exclui, tal como o EIIL. O ZIN **não** dá garantia ao Fishr-EI. Pelo contrário: implica que o Fishr-EI, como o EIIL, só funciona graças a um viés indutivo, que tem de ficar explícito. A formulação mais defensável seria esta: "o EIIL e o Fishr-EI apostam ambos no viés de que o ERM de referência se apoia sobretudo na feature espúria; o Fishr-EI muda a estatística usada para partir os dados (variância dos gradientes em vez da média), não o tipo de garantia". É isto que o ZIN pede na conclusão ("make the role of inductive biases more explicit", p. 10).

**Consequência prática:** o MCOLOR (código em `eiil/opt_env/irm_mcolor.py` e `eiil/exps/mcolor.sh`) é o contraexemplo natural. Como o Fishr-EI parte do mesmo pressuposto que o EIIL, é provável que também falhe aí (NÃO CONFIRMADO, falta corrê-lo). Apresentá-lo como limite assumido reforça a credibilidade do trabalho em vez de a enfraquecer.

## Relação com o Fishr-EI
- **Parecido:** infere ambientes sem etiquetas, em duas fases (inferir a partição e depois treinar com penalização de invariância), e escolhe a partição que maximiza a penalização.
- **Diferente:** a partição do ZIN é função de uma variável auxiliar Z (ρ(z)), o que lhe dá garantias de identificabilidade. O Fishr-EI faz uma partição por exemplo, a partir de (x,y), sem Z e sem garantias. Além disso, o ZIN maximiza a penalização IRMv1 (primeira ordem) e o Fishr-EI maximiza a de segunda ordem do Fishr.

## Linha para o slide de literatura
ZIN: sem partição de ambientes, a invariância não é identificável; aprende a partição a partir de informação auxiliar Z.

## Evidência
| Afirmação | Secção/página | Frase exata curta |
|---|---|---|
| Impossibilidade sem viés indutivo ou informação extra | Abstract, p. 1 | "fundamentally impossible without further inductive biases" |
| Teorema 1: features alternativas com o mesmo P(X,Y) | Sec. 4, Teor. 1, p. 5 | "Let Xv and Xs be respectively the invariant and spurious features, with label Y." |
| Definição do MCOLOR | Sec. 4, p. 4 | "We name this variant of CMNIST as MCOLOR" |
| O EIIL falha no MCOLOR por causa do seu viés indutivo | Sec. 4, p. 4-5 | "This is due to the inductive bias of EIIL" |
| Tabela 1, MCOLOR teste: EIIL 17.8, ERM 80.1, IRM 84.7 | Tabela 1, p. 5 | (valores numéricos) |
| K é hiperparâmetro | Sec. 5.1 | "Here K is a pre-specified number (a hyper-parameter)." |
| Risco por ambiente normalizado por n, não por Σρ | Sec. 5.1 | "1/n Σ ρ^(k)(z_i) ℓ(...)" (fórmula) |
| Pesos por exemplo (EIIL) violam as condições | Sec. 5.1, p. 6 | "Assigning independent weights to each data sample" |
| ...e podem falhar a identificar a invariância | Sec. 5.1, p. 6 | "may fail to identify invariant features" |
| A partição do EIIL depende do modelo dado | Sec. 5.1 | "relies on the given model and lacks a theoretical guarantee" |
| Condição 1 (Invariance Preserving) | Sec. 5.2, p. 7 | "Given invariant feature Xv and any function ρ(·), it holds that" |
| Condição 2 (Non-invariance Distinguishing) | Sec. 5.2, p. 7 | "For any feature Xk s ∈ Xs, there exists a function ρ(·)" |
| As condições são fortes | Sec. 5.3 | "Conditions 1 and 2 may appear rather strong." |
| ...mas são necessárias | Sec. 5.3 | "they are also necessary conditions for ZIN" |
| Corolário 1: ρ = h(Y), h(X,Y), h(Index(X,Y)) violam a Cond. 1 | Sec. 5.3, p. 7 | "Condition 1 is violated for the following cases:" |
| Z não pode ser pai nem filho de Y | Sec. 5.4, p. 8 | "Z cannot be the parent or child of Y" |
| O ERM enviesado do EIIL não é garantido | Sec. 6.1 | "the trained biased model is not guaranteed" |
| Temporal, p_s=(0.999,0.7), p_v=0.9: EIIL 38.41/16.80, ZIN 87.50/85.36, ERM 75.37/57.31, IRM 87.57/85.47 (média/pior) | Tabela 2, p. 9 | "Test Mean and Worst accuracy (%) on four temporal heterogeneity synthetic datasets." |
| ρ e f são MLPs de 2 camadas com 32 unidades | Sec. 6 | "two-layer MLP with 32 hidden units" |
| Escolha de Z na House Price | Sec. 6.2 | "We choose the built year as auxiliary information for ZIN." |
| O clima no Landcover viola as condições | Sec. 6.2 | "violating our conditions on Z" |
| Estágio 1 sem garantia | Sec. 6.2 | "the first stage may not be guaranteed" |
| Treino em 2 estágios (estágio 2 com ρ fixo) | Ap. C | "Fix ρ and minimize Eq. (13) over (ω, Φ)." |
| Limitação: sem garantia com redes não lineares | Sec. 7 | "lack of theoretic guarantee with general nonlinear feature extractors" |
| Apelo a explicitar vieses indutivos | Sec. 7, p. 10 | "make the role of inductive biases more explicit" |
| O artigo não tem experiência de ruído de etiqueta variável | (todo o artigo) | NÃO CONFIRMADO (não encontrado) |

## Código vs artigo
- **Penalização via escalar dummy (IRMv1) em vez de ∇_ω:** `algorithms/infer_irmv1.py:32-40` deriva em ordem a `scale` (escalar 1.0, `main.py:71`). O artigo (Eq. 13) escreve ‖∇_ω R_ρ(k)‖².
- **K=2 com sigmoide:** `algorithms/model.py:190-199` (`InferEnv`, saída 1 com Sigmoid, e o ambiente 2 é 1-ρ em `infer_irmv1.py:30-31`). É equivalente ao simplex com K=2. Para K>2, usa-se `InferEnvMultiClass` com Softmax (`model.py:206-215`).
- **Normalização por N:** `infer_irmv1.py:30-31` usa `.mean()` sobre todos os exemplos, de acordo com a Sec. 5.1 (1/n, não Σρ).
- **Dimensão escondida:** o artigo diz 32. O código usa `hidden_dim` e `hidden_dim_infer` com 16 por omissão (`main.py:30-31`, `model.py:193`, `model.py:209`), e os comandos do README para `logit_z` e CelebA não os alteram. Só a House Price usa 64/32.
- **lr de ρ fixa:** Adam com lr=0.001, hardcoded (`infer_irmv1.py:18`, `infer_irmv1_multi_class.py:18`), independente de `--lr`.
- **Estágio 1 = annealing:** ρ só é atualizado quando `step < penalty_anneal_iters` (`infer_irmv1.py:43-47`), em simultâneo com o ERM do classificador; depois fica congelado e entra a penalização (`main.py:96-97`). Bate com o Ap. C.
- **Escala da loss:** quando λ>1, a loss é dividida por (1+λ) (`main.py:102-103`), herança do código IRM original. O artigo não o refere.
- **Z normalizado com média e desvio escalares globais**, não por dimensão (`infer_irmv1.py:22`), o que importa para Z multidimensional (CelebA, 7 atributos binários).
- **Landcover (mini-batch):** a penalização é `grad1*grad2` sobre as metades par e ímpar do batch (`infer_irmv1_multi_class.py:36-48`), um estimador não enviesado de ‖∇‖². Difere da Eq. 13.
- **Bug relevante para a hipótese do grupo:** `eiil/exps/cmnist_with_specified_label_noise.sh:9` define `LABEL_NOISE=${1-0.05}`, mas a variável nunca é passada aos comandos Python (linhas 17-51). O "sweep" `eiil/exps/cmnist_label_noise_sweep.sh` corre portanto sempre com o default `--label_noise 0.25` (`eiil/opt_env/irm_cmnist.py:196`) e escreve no mesmo `results_dir`. Quem reutilizar estes scripts para estudar o EIIL com ruído de etiqueta tem de acrescentar `--label_noise $LABEL_NOISE` e um `results_dir` por nível de ruído.
- **O EIIL dentro do framework ZIN** (`algorithms/eiil.py:7-8`) usa pesos por exemplo `randn` e Adam com lr=0.001, sem o ERM de referência pré-treinado do EIIL original. Não é a implementação do Creager et al.: para comparação, usar a pasta `eiil/`.
- **Requisitos:** torch==1.3.1 e torchvision==0.4.2 (README), além de `.cuda()` hardcoded (por exemplo `main.py:71`). Não corre em CPU sem alterações.
