# Verificação independente do Fishr-EI, ronda 1 (5 dez 2026)

Material verificado: `shared/fishr_ei.py`, `theory/toy/lin.py`, `tests/test_fishr_ei.py`, contra
`/home/claude/spec/fishr_ei_spec.md`, e a compatibilidade com `cmnist/splits.py`,
`cmnist/select_inference.py`, `cmnist/reference.py`, `cmnist/common.py`. Nada disso foi alterado.
Testes do verificador: `tests/verifier/test_verifier.py`. Referência: repo oficial do EIIL
(`opt_env/utils/opt_utils.py`, `split_data_opt`).

## Veredito: PASSA COM RESSALVAS

A matemática da especificação está certa e o código implementa-a fielmente. A procura chega ao
ótimo global em 238 de 240 casos aleatórios por força bruta (pior caso: 99,4% do ótimo). A
integração com `cmnist/splits.py` funciona com torch real. Há um defeito real mas latente na
escolha do melhor recomeço (tolerância absoluta), uma consequência importante de ignorar `lr` na
seleção de hiperparâmetros, e o toy reconstruído não reproduz os números do Checkpoint 2.
Nada é bloqueante.

## 1. Derivação (feita antes de ler o código)

Seja H~ a matriz N x d com linhas h~_i, e Σ_i h~_i = 0 por construção.

* **D(q) = (2/N) Σ q_i h~_i.** (1/N)Σ q_i h~_i − (1/N)Σ (1−q_i) h~_i = (1/N)Σ (2q_i − 1) h~_i
  = (2/N)Σ q_i h~_i − (1/N)Σ h~_i, e o último termo é 0. Correto.
* **Tudo num grupo dá 0.** q = 0 dá D = 0; q = 1 dá (2/N)Σ h~_i = 0. Correto. Também
  D(1 − q) = −D(q), por isso o objetivo não muda quando se trocam os nomes dos grupos.
* **Convexidade.** ||D(q)||² = (4/N²) qᵀ H~ H~ᵀ q, uma forma quadrática semidefinida positiva,
  logo convexa em q ∈ [0,1]^N. O máximo de uma função convexa num politopo é atingido num
  vértice. Correto (atinge-se *num* vértice, não necessariamente num único).
* **Alternância monótona.** Com v(A) = Σ_{i∈A} h~_i e û = v(A)/||v(A)||, o passo escolhe
  A' = {i : ûᵀh~_i > 0}, que maximiza Σ_{i∈A} ûᵀh~_i sobre todos os A. Então
  ||v(A')|| ≥ ûᵀv(A') ≥ ûᵀv(A) = ||v(A)||. É uma subida monótona e, como há um número finito de
  divisões, termina. Se houver igualdade, v(A') é paralelo a û e o passo seguinte repete A',
  por isso não há ciclos. Correto.

**Nenhuma afirmação da especificação está errada.** Uma observação que a especificação não diz e
que convém dizer no relatório: com π_A = |A|/N e m_A a média de h no grupo A,

  D(q) = 2 π_A π_B (m_A − m_B)

(verificado numericamente em `test_D_formula_and_identity`). Daqui saem duas coisas:
1. Há um termo de equilíbrio *implícito*, π_A π_B, que favorece divisões mais equilibradas. Por
   isso o grupo encontrado tende a ser maior do que um grupo minoritário verdadeiro de 15%: no
   toy a ruído 0.25 o grupo inferido tem 25% e contém praticamente toda a minoria (7650 de 7653)
   mais 4831 exemplos da maioria. Isto limita a pureza a cerca de 0.90 e não é um erro do código.
2. m_A − m_B é a diferença de segundos momentos em torno da média **global**, ou seja,
   (Var_A − Var_B) + ((μ_A − μ)² − (μ_B − μ)²). O critério também separa grupos com médias de
   gradiente diferentes, não só variâncias diferentes. Não é exatamente a penalização do Fishr
   aplicada aos grupos inferidos.

## 2. Revisão linha a linha de `shared/fishr_ei.py`

| Ponto | Linhas | Estado |
|---|---|---|
| Centragem sobre todos os N (média de g e depois de h) | 78, 83 | OK, igual à minha implementação com ciclos (`test_h_tilde_matches_spec...`, média 5.0 para apanhar uma centragem errada) |
| Quadrado coordenada a coordenada | 82 | OK (`g * g`) |
| Sinal da maximização | 103, 108, 173 | OK: A = {h~·u > 0} e fica o maior objetivo |
| Critério de paragem | 105 | OK: para quando A não muda; converge em 2 a 5 passos nos dados testados |
| Escolha do melhor recomeço | 173 | **Defeito** (problema 1) |
| Empates (h~·u = 0) | 103 | Vão para o grupo 0. Não mudam o objetivo; os duplicados ficam juntos (testado) |
| u = 0 | 101-102 | Só acontece com A vazio ou H~ = 0; devolve sem rebentar e com aviso de colapso (testado). Com A = todos, u é ruído numérico e a procura continua, o que é inofensivo |
| Tipos devolvidos | 177, 183 | q float32 em {0,1}, split int8, numpy mesmo com entrada torch (testado) |
| Aviso de colapso | 178-182 | OK, limiar 0.05 igual a `MIN_GROUP_FRACTION`; só avisa |
| Interface para `splits.py` | 133 | OK: `infer_envs(grads, y, n_steps=, lr=, seed=)`, `_as_hard` aceita `(q, split)` e q sozinho (testado) |
| `lr` ignorado | 144-145, 159-160 | Razoável para uma procura combinatória, mas tem consequências (problema 2) |
| `error_split` | 202-205 | OK para `ref["pred"]`; risco com logits (problema 4) |
| Comparação com o EIIL | n/a | O EIIL também pondera por 1/N (`.mean()` sobre todos os exemplos) e usa as etiquetas tal como estão; a escolha de 1/N no D é coerente com o EIIL. O EIIL faz descida por Adam em logits contínuos, e daí vêm `n_steps` e `lr`, que aqui não têm equivalente |

## 3. Problemas encontrados

1. **Importante (latente).** `shared/fishr_ei.py:173`: `obj > best[1] + 1e-15` usa tolerância
   absoluta. O objetivo escala com c⁴ quando os gradientes escalam com c, e com gradientes pequenos
   fica sempre o recomeço 0. Com g·1e-5 o objetivo final piorou em 36 de 60 casos
   (`test_best_restart_is_scale_invariant`, que falha). Nos dados do CMNIST e do toy o objetivo
   vai de 1e-2 a 1e2 e o problema não aparece. Mas no Waterbirds aparece se os gradientes vierem
   do BackPACK `BatchGrad` sem multiplicar por N (ficam divididos por ~4795, e o objetivo cai cerca
   de 5e14 vezes). **Correção:** `if best is None or obj > best[1] * (1 + 1e-12):`. Confirmei
   numa cópia corrigida que o teste passa a dar 0/60.
2. **Importante.** `shared/fishr_ei.py:159-160` com `cmnist/select_inference.py:141-142, 154, 123-127`:
   como `lr` é ignorado e a procura converge em menos de 10 passos, os 4 candidatos da grelha por
   defeito (n_steps ∈ {1000, 5000} × lr ∈ {1e-3, 1e-2}) dão exatamente a mesma divisão (testado em
   `test_make_split_integration`). Consequências: (a) o Fishr é treinado 4 vezes com a mesma
   divisão por seed e ruído, ou seja, 3/4 do custo da seleção do Fishr-EI é desperdiçado; (b) com
   treino determinístico, o desempate em `choose` escolhe sempre n_steps=1000 e lr=0.01, valores
   sem significado que acabam em `inference_hparams.json`; com não-determinismo da GPU, a
   "escolha" é ruído. **Correção:** correr
   `python cmnist/select_inference.py --fishr-ei-steps 100 --fishr-ei-lrs 0` (um só candidato) e
   dizer no relatório que o Fishr-EI não tem hiperparâmetros de inferência escolhidos. Em
   `fishr_ei.py:159-160`, trocar o `pass` morto por `del lr` e por um comentário a dizer isto.
   Se se quiser um hiperparâmetro verdadeiro, expor `n_restarts`.
3. **Importante (interpretação, não código).** Na docstring `shared/fishr_ei.py:11-14` e na
   especificação falta a identidade D = 2π_Aπ_B(m_A − m_B). A frase "não degenera sem termo de
   equilíbrio" é verdadeira, mas há um equilíbrio implícito que puxa o grupo inferido para tamanhos
   maiores do que o da minoria verdadeira, e o critério também reage a diferenças de média do
   gradiente. **Correção:** acrescentar a identidade à docstring e ao relatório. Isto explica o
   teto de pureza de cerca de 0.90 no toy.
4. **Menor.** `shared/fishr_ei.py:202-205`: se `pred` forem logits, corta em 0.5 em vez de 0 e dá
   uma divisão errada sem avisar (`test_error_split_logits_footgun`). `splits.py` passa
   `ref["pred"]` (0/1), por isso o CMNIST não é afetado; o Waterbirds pode ser. **Correção:**
   recusar valores fora de [0,1] com um `ValueError`, ou acrescentar um argumento `threshold`.
5. **Menor.** Os 10 recomeços nem sempre chegam ao mesmo ótimo: com 5 sementes o objetivo variou
   entre 453.250 e 453.321 (0.016%), e na força bruta 2 de 240 casos ficaram num ótimo local
   (pior razão 0.994). **Correção:** opcional, porque os recomeços são baratos (~0.4 s cada no
   CMNIST): `n_restarts=20` por defeito.
6. **Importante (toy).** `theory/toy/lin.py:3-8` diz "Mesma ideia" que o toy original, mas não
   reproduz a métrica da especificação (ver secção 5): a pureza do Fishr-EI dá 0.882 a 0.906 em vez
   de 0.925 a 0.943, e a da divisão pelos erros dá 0.828 a 0.993 em vez de 0.909 a 0.996.
   **Correção:** não apresentar os números de Checkpoint 2 como reproduzidos por este ficheiro.
   Escrever no cabeçalho que é uma reconstrução com outros parâmetros e reportar os números novos,
   ou recuperar os parâmetros originais (provavelmente a forma era menos preditiva do que a cor a
   todos os níveis de ruído, como no CMNIST).
7. **Menor.** `shared/fishr_ei.py:100`: `h_tilde[a].sum(axis=0)` copia o subconjunto em cada passo.
   O pico de memória é cerca de 6 vezes a entrada float32 (ver secção 4); está aceitável, mas
   `a.astype(float) @ h_tilde` evita a cópia.
8. **Menor.** `shared/fishr_ei.py:101-102`: com u = 0 devolve `converged=False`, o que em
   `info` sugere falta de passos quando na verdade é um ponto degenerado. Cosmético.

## 4. Resultados dos testes

`python -m pytest tests -q` (com torch 2.15.0 instalado do PyPI): **35 passed, 1 failed**.
* Testes do autor (`tests/test_fishr_ei.py`): 14/14 passam. Sem torch eram 13 + 1 saltado.
* Testes do verificador (`tests/verifier/test_verifier.py`): 21 passam e 1 falha, de propósito:
  `test_best_restart_is_scale_invariant` documenta o problema 1 e passa com a correção proposta.

Números dos meus testes:
* (a) Força bruta (N de 4 a 14, d de 1 a 7; gaussianos, t de Student com 2 g.l. e gradientes de
  logística): **ótimo global em 238/240 casos**, pior razão 0.994. O objetivo de `info` coincide
  sempre com o recalculado.
* (b) Mesma média, variâncias diferentes: pureza 0.949 (10%, d=10, ×3), 0.988 (30%, d=20, ×2),
  0.966 (20%, d=50, ×1.7), 0.829 (50%, d=5, ×2) e 0.817 (30%, d=1, ×3). Nos dois últimos as
  distribuições sobrepõem-se e a divisão encontrada tem objetivo 1.4 a 1.5 vezes maior do que a
  verdadeira, por isso o limite vem do critério e não da procura. Com d=1 confirmei que a divisão
  é exatamente o ótimo global {h~ > 0}.
* (c) Grupos iguais: pureza entre 0.502 e 0.520 em 5 sementes.
* (d) Permutação: divisão exatamente permutada e mesmo objetivo; determinismo dada a semente: OK.
* (e) Logística (Newton, sem sklearn) com atributo espúrio, cor 85%: a ruído 0.25 (w_forma 0.91,
  w_cor 1.71) a pureza do Fishr-EI é **0.920** e a dos erros 0.982, contra trivial 0.848; a ruído
  0.10 (w_forma 1.86, w_cor 1.64) a do Fishr-EI é **0.897** e a dos erros 0.868.
* (f) Escala, com 10 recomeços: N=50 000, d=391: **4.7 s**, pico de 448 MiB (entrada de 75 MiB),
  3 passos. N=4 795, d=2 049: **1.6 s**, pico de 225 MiB.
* (g) `make_split("fishr_ei", ...)` com torch real: int8 0/1, pureza > 0.95 num caso sintético,
  4 candidatos de (n_steps, lr) idênticos, e `_as_hard` correto para tuplo e para q.

## 5. Toy (`python theory/toy/lin.py --seeds 5`)

```
ruído  w_forma w_cor  pureza_FishrEI  pureza_erros  concord.  grupo_mín  trivial
0.05     2.84   1.60   0.888 ± 0.001   0.828         0.934     0.124      0.848
0.10     2.06   1.67   0.891 ± 0.001   0.839         0.907     0.208      0.848
0.15     1.61   1.69   0.882 ± 0.001   0.888         0.894     0.257      0.848
0.20     1.28   1.70   0.882 ± 0.001   0.955         0.890     0.268      0.848
0.25     1.01   1.71   0.906 ± 0.003   0.993         0.908     0.246      0.848
```
* **Contra a especificação:** o trivial (0.848) bate certo. O Fishr-EI fica 3 a 6 pontos acima do
  trivial, mas abaixo do intervalo 0.925 a 0.943. A divisão pelos erros só bate certo a ruído alto
  (0.993 contra 0.996); a 0.05 dá 0.828, **abaixo do trivial**.
* **Porquê, e se há sinais de erro no código:** não há. Com 100 recomeços o resultado é o mesmo, e
  o objetivo da divisão encontrada é muito maior do que o da verdadeira (0.061 contra 0.007 a ruído
  0.05; 0.244 contra 0.199 a ruído 0.25), por isso a procura funciona e o teto vem do critério (ver
  o termo π_Aπ_B na secção 1). A divisão pelos erros fica abaixo do trivial a ruído baixo porque
  neste toy a forma pesa mais do que a cor (w_forma 2.84 > w_cor 1.60): os erros do ERM são
  sobretudo exemplos com a etiqueta trocada em que a cor *concorda* com a etiqueta, ou seja, caem
  no grupo maioritário. No CMNIST a forma prevê a 75% e a cor a 85-90%, por isso o ERM apoia-se na
  cor. É um sinal de que a reconstrução não usa os parâmetros do toy original. `standardize=True`
  não muda nada (0.886).
* **É razoável?** Como sanidade, sim: bate o trivial em todos os níveis e é estável entre sementes
  (desvio ≤ 0.003). Como reprodução dos números do Checkpoint 2, não (problema 6).

## 6. O que não consegui verificar

* Execução com dados reais do CMNIST (`data/` está vazio, sem MNIST nem `.npz` de referência) e,
  por isso, `reference.py` e `select_inference.py` de ponta a ponta. Só verifiquei a interface e as
  consequências com dados sintéticos.
* Waterbirds (features ResNet-50 reais, d=2049): só a escala com dados sintéticos. Não sei a escala
  real dos gradientes, que decide se o problema 1 aparece.
* O toy original do Checkpoint 2 (perdido), por isso não sei se os números de 0.925 a 0.943 vieram
  de outros parâmetros ou de outra formulação (por exemplo, a não centrada).
* Não-determinismo em GPU (corri só em CPU).

## Nota

`theory/toy/results.txt` apareceu durante a verificação (18:10). Não fui eu que o criei; tem os
mesmos números da secção 5. `shared/fishr_ei.py` (md5 9f03c949…) não mudou durante a revisão.
