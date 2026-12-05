# Fishr

- **Referência:** Alexandre Ramé, Corentin Dancette, Matthieu Cord. "Fishr: Invariant Gradient Variances for Out-of-Distribution Generalization". ICML 2022 (PMLR v162). arXiv:2109.02934 (lido: v3, 2022-06-01), https://arxiv.org/abs/2109.02934
- **Repo oficial:** https://github.com/alexrame/fishr, commit `7b8fdf1e0b15226ded9b58efd37698e74e616ab7` (2022-05-25, "Accepted at ICML!"). Oficial confirmado: a página arXiv diz "Our code is available at https://github.com/alexrame/fishr." e o README diz "Official PyTorch implementation".
- **Nota de fontes:** o proxy bloqueou o download direto do PDF (arxiv.org, PMLR e OpenReview deram 403). O texto do artigo foi lido via WebFetch do arXiv v3, que devolve citações extraídas por um modelo auxiliar; as citações abaixo devem ser exatas, mas convém confirmar no PDF antes de as pôr no relatório. A numeração de secções/tabelas é a do v3 (o README do repo usa a numeração de uma versão anterior, ver "Código vs artigo").

## O que faz
Para cada ambiente e, calcula a variância (só diagonal, centrada pela média do ambiente) dos gradientes por exemplo, v_e, e penaliza a distância L2 ao quadrado de cada v_e à média entre ambientes: L = (1/|E|) Σ_e R_e + λ (1/|E|) Σ_e ||v_e − v||². Motivação: v_e aproxima a diagonal do Hessiano/Fisher, logo alinhar v_e alinha localmente as paisagens de perda por domínio.

### Penalização exata (artigo vs código)
- **Gradientes por exemplo:** g_e^i; G_e = [g_e^i] de tamanho n_e × |θ| (Sec. 3.1).
- **Centragem por ambiente:** Eq. 2, v_e = Var(G_e) = 1/(n_e−1) Σ_i (g_e^i − ḡ_e)². No código, média do próprio ambiente: `coloredmnist/train_coloredmnist.py:185-187`, `domainbed/algorithms.py:1260-1261`. O artigo diz que centrar ou não é quase equivalente (App. C.2.4).
- **Só diagonal:** Remark 3.3, variância em vez de covariância, de |θ|² para |θ| componentes. Código: `(grads).pow(2).mean(dim=0)`, `train_coloredmnist.py:192`, `algorithms.py:1262`.
- **Última camada:** Remark 3.1 permite um subconjunto de θ; no DomainBed aplicam sempre só no classificador ω (Sec. 4.2.2). No CMNIST o artigo testa θ, ω e φ (Tabela 3); o repo implementa só ω: `self.classifier = extend(nn.Linear(hidden_dim, 1))` (`train_coloredmnist.py:133`) e `inputs=list(classifier.parameters())` (`:173`). Pesos e bias da última camada.
- **BackPACK:** `extend()` no classificador e na perda + `backpack(BatchGrad())` com `create_graph=True` para a penalização ser diferenciável (`train_coloredmnist.py:166-174`, `algorithms.py:1178, 1188, 1238-1241`). O artigo: gradientes individuais "at almost no time overhead" (Sec. 4.2.2). Requer CUDA (`.cuda()` em todo o script CMNIST), torch 1.8.1 (argumento `inputs=` do `backward`), backpack 1.3.0 (`requirements.txt`).
- **EMA (só DomainBed):** com minibatches, casam v̄_e^t = γ v̄_e^{t−1} + (1−γ) v_e^t (Sec. 4.2.2) e, de facto, (1/(1−γ)) v̄_e^t (App. D.1). Código: `domainbed/lib/misc.py:31-56`, γ=0.95 por defeito (`hparams_registry.py:102`). No CMNIST não há EMA (batch = ambiente inteiro).

### Warmup/annealing e passos no Colored MNIST
- Setup do IRM sem alterações: MLP de 3 camadas (hidden 390), 501 "épocas", batch 25 000 (cada ambiente inteiro, logo 1 passo = 1 época, gradiente full-batch por ambiente), 25% de label flipping, 10 corridas (Sec. 4.1, App. C.1). Código: `train_coloredmnist.py:44, 49-57, 113-118`.
- Schedule de duas fases herdado do IRM: λ "low until epoch 190 and then jumps to a large value" (Sec. 4.1); warmup 190, λ = 91257.186 (App. C.1). Os hiperparâmetros foram otimizados para o IRM, não para o Fishr (Tabela 3).
- No código CMNIST, antes do passo 190 o peso é **1.0, não 0** (`train_coloredmnist.py:275`), ou seja o warmup não é ERM puro; depois a perda total é dividida por λ (`:277-279`), pelo que na fase 2 a NLL entra com peso ~1/91257. Sem reset do Adam.
- No DomainBed o peso é 0 antes do warmup e o Adam é reiniciado no passo do warmup (`algorithms.py:1214-1220`); λ ~ 10^U(1,4), warmup ~ U(0,5000), γ ~ U(0.9,0.99) (`hparams_registry.py:100-102`, App. D.3).
- O papel do warmup segundo o artigo: define quando a regularização é ativada (Sec. 4.2.2; Algoritmo 1 só soma λ·L_Fishr se iter ≥ i_warmup). Intuição implícita: deixar o modelo aprender features úteis antes de impor invariância. Não encontrei no artigo uma ablação sobre o valor do warmup no CMNIST: NÃO CONFIRMADO.

### Ambientes desconhecidos/inferidos
O artigo assume domínios conhecidos e só menciona inferência numa nota lateral da Sec. 2, citando o EIIL (Creager et al., 2021). Não testa nem discute Fishr com ambientes inferidos; não encontrei secção de limitações sobre isto (NÃO CONFIRMADO como limitação explícita).

## De que precisa
- Etiquetas de ambiente no treino (obrigatório; a penalização é calculada por ambiente).
- Etiquetas de grupo/ambiente de teste na validação: não para treinar, mas a seleção de modelos importa muito (DomainBed: Oracle 68.8 vs Training-domain 52.0 no CMNIST, README do repo).
- Sem modelo de referência.
- Hiperparâmetros críticos: λ, iteração de warmup, γ da EMA (com minibatches), e que camadas entram (ω vs θ).

## Onde falha / limitações
- Precisa de partição em ambientes (limitação estudada pelo grupo); só a refere como inferível de passagem.
- Diagonal e só última camada são aproximações por eficiência ("we trade off theoretical guarantees for efficiency", Remark 3.2); a covariância completa só é viável no classificador por memória.
- No CMNIST usa hiperparâmetros afinados para o IRM e seleção pelo teste implícita (setup do IRM); com seleção training-domain no DomainBed o ganho no CMNIST quase desaparece (51.5 ERM vs 52.0 Fishr, README).
- Os próprios autores dizem que o CMNIST é insuficiente como benchmark (Sec. 4.1).

## Relação com o Fishr-EI
- Igual: o Fishr-EI usa exatamente a estatística do Fishr (variância diagonal dos gradientes por exemplo da última camada) como critério para escolher a partição, e depois treina o Fishr standard com ela. O artigo aponta o EIIL para inferir partições, mas o EIIL usa a penalização IRMv1 (1.ª ordem); o Fishr-EI é a versão de 2.ª ordem coerente com o próprio Fishr.
- Inconsistência a assinalar: no Fishr-EI h_i = (g_i − ḡ)² centra pela **média global**, enquanto o Fishr centra **por ambiente**. Para um ambiente inferido e, mean_{i∈e} h_i = v_e + (ḡ_e − ḡ)², logo o objetivo do Fishr-EI inclui um termo de diferença de médias de gradiente (sinal de 1.ª ordem, tipo IRM/EIIL) que a penalização do Fishr não vê. Pode ser bom (mais sinal) ou explicar comportamentos parecidos com o EIIL; o artigo só diz que centrar ou não é "almost equivalent" no treino (App. C.2.4), não na inferência. Com 2 ambientes, ||(2/N) Σ q_i h~_i||² = (2 n1 n2 / N²)² ||h̄_1 − h̄_2||², que no caso equilibrado coincide com a penalização do Fishr (||v_1 − v_2||²/4) e penaliza divisões desequilibradas.

## Linha para o slide de literatura
Fishr: alinha entre ambientes a variância diagonal dos gradientes por exemplo da última camada; exige etiquetas de ambiente.

## Evidência
| Afirmação | Secção/página (arXiv v3) | Frase exata curta |
|---|---|---|
| Repo oficial | página abs arXiv | "Our code is available at https://github.com/alexrame/fishr." |
| Domínios conhecidos no treino | Sec. 2 | "In training, we have access to different domains" |
| Inferência de ambientes só como nota lateral (EIIL) | Sec. 2 | "these partitions may be inferred if not provided (Creager et al., 2021)" |
| Definição de G_e | Sec. 3.1 | "we compute the domain-level gradient variance vectors of size" |
| Penalização (Eq. 3) e objetivo (Eq. 4) | Sec. 3.1 | "Hence, our Fishr regularization is:" |
| Subconjunto de pesos | Sec. 3.1, Remark 3.1 | "they will often be computed only on a subset of θ" |
| Centragem | App. A.2 | "we match centered gradient variances" |
| Centrar ou não, quase igual | App. C.2.4 | "centering or not the variance are almost equivalent" |
| Só diagonal | Sec. 3.2.3, Remark 3.3 | "using gradient variance rather than gradient covariance" |
| Troca garantias por eficiência | Sec. 3.2.3, Remark 3.2 | "we trade off theoretical guarantees for efficiency" |
| Só classificador no DomainBed | Sec. 4.2.2 | "We systematically apply Fishr only in the classifier" |
| BackPACK | Sec. 4.2.2 | "at almost no time overhead" |
| EMA | Sec. 4.2.2 | "The closer γ is to 1, the smoother the variance" |
| Correção (1−γ) | App. D.1 | "we match 1/(1−γ) v̄_e^t" |
| Papel do warmup | Sec. 4.2.2 | "the warmup iteration defines the step at which we activate the regularization" |
| Algoritmo 1 só ativa após warmup | Alg. 1 | "if iter ≥ i_warmup then" |
| Schedule CMNIST | Sec. 4.1 | "low until epoch 190 and then jumps to a large value" |
| Valores CMNIST | App. C.1 | "penalty anneal iters (or warmup iter) of 190" |
| Épocas e batch | App. C.1 | "501 epochs and batch size 25,000" |
| Setup do IRM | Sec. 4.1 | "we strictly follow the IRM implementation" |
| Hiperparâmetros do IRM | Tabela 3 (legenda) | "All methods use hyperparameters optimized for IRM" |
| Ruído de etiqueta 25% | Sec. 4.1 | "the labels are flipped with 25% probability" |
| 10 corridas | Sec. 4.1 | "averaged over 10 runs with standard deviation" |
| Resultados CMNIST (teste): ERM 14.0, IRM 65.6, V-REx 67.2, Fishr θ 71.2, Fishr ω 69.5, Fishr φ 73.8 | Sec. 4.1, Tabela 3 | (valores da tabela) |
| CMNIST insuficiente | Sec. 4.1 | "the main drawback of Colored MNIST is its insufficiency" |
| Grelhas DomainBed | App. D.3 | "Uniform(0, 5000)"; "Uniform(0.9, 0.99)" |

## Código vs artigo
1. **Bug no parser (CONFIRMADO):** `coloredmnist/train_coloredmnist.py:38-39` falta a vírgula depois de `'fishr_offdiagonal'`, e o Python concatena as strings: `choices` fica `['erm','irm','rex','fishr','fishr_offdiagonalfishr_notcentered']`. Testado com argparse: `--algorithm fishr_offdiagonal` e `--algorithm fishr_notcentered` dão "invalid choice". Passar a string concatenada é aceite e corre Fishr normal (`startswith("fishr")` em `:267`, mas nem `:186` nem `:188` disparam). Consequência: as variantes da Tabela 7 (App. C.2.4) não são reproduzíveis sem corrigir a linha 38.
2. **README troca as descrições das variantes:** `README.md:78-79` diz que `fishr_offdiagonal` é "without centering" e `fishr_notcentered` é "full covariance"; o código (`train_coloredmnist.py:38-39, 186-190`) faz o contrário (o código está certo pelos nomes).
3. **Numeração desatualizada no README:** `README.md:55, 74, 76` falam de "Table 2 in Section 6.A", "Table 5 in Appendix C.2.3", "Table 6 in Appendix C.2.4"; no v3 são Tabela 3 (Sec. 4.1) e Tabela 7 (App. C.2.4).
4. **Warmup não é ERM no CMNIST:** λ = 1.0 antes do passo 190 (`train_coloredmnist.py:275`), enquanto o Algoritmo 1 só soma a penalização após o warmup. Coerente com o "low" da Sec. 4.1, incoerente com o Alg. 1 e com o DomainBed (peso 0, `algorithms.py:1214`).
5. **Divisão da perda por λ** após o warmup (`train_coloredmnist.py:277-279`), herdada do IRM; não descrita no artigo (NÃO CONFIRMADO no texto).
6. **Reset do Adam no warmup** no DomainBed (`algorithms.py:1217-1220`); não encontrado no artigo.
7. **Escala da penalização:** Eq. 3 tem 1/|E| e norma L2². CMNIST soma os 2 ambientes sem 1/|E| (`train_coloredmnist.py:258-261`, fator 2) e usa `.sum()` (`:203`). DomainBed divide por |E| (`algorithms.py:1294`) mas `l2_between_dicts` usa `.mean()` sobre coordenadas (`domainbed/lib/misc.py:29`), ou seja divide também por |ω|. Só muda a escala, mas o λ não é transferível entre os dois códigos.
8. **Normalização da variância:** Eq. 2 usa 1/(n_e−1); o código usa média 1/n_e (`train_coloredmnist.py:192`, `algorithms.py:1262`). Irrelevante com n_e = 25 000.
9. **Reescala dos gradientes por exemplo:** a BCE com redução média faz o BackPACK devolver g_i/N, corrigido com `* labels.size(0)` (`train_coloredmnist.py:184`); no DomainBed usa-se `reduction='none'` + `.sum()` (`algorithms.py:1188, 1237`). Detalhe essencial para quem reimplementar.
10. **Variante de covariância completa** normaliza por n·d em vez de n (`train_coloredmnist.py:189-190`); não descrito no artigo.
11. **Só Fishr ω no repo:** a Tabela 3 reporta Fishr θ (71.2) e φ (73.8), mas o script só implementa ω (`train_coloredmnist.py:133, 173`); o README reporta 69.5 (= Fishr ω).
12. **Média entre ambientes não ponderada** pelo tamanho (`train_coloredmnist.py:249-257`, `algorithms.py:1275-1289`), coerente com a Eq. 3.
