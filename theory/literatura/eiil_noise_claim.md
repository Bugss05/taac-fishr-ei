# Verificação: EIIL e ruído de etiqueta no Colored MNIST

Fonte: Creager, Jacobsen & Zemel, *Environment Inference for Invariant Learning*, ICML 2021 (PMLR 139), arXiv 2010.07249v5.
Repo oficial: github.com/ecreager/eiil (clonado com --depth 1).

## Veredicto: PARCIALMENTE CERTA

- A explicação está certa: o resultado depende do modelo de referência ERM.
- O regime está errado: o EIIL **falha com ruído baixo** (θy < 0.1), não com ruído médio. Com ruído médio fica a meio caminho (pior que o IRM, melhor que o ERM). Com ruído alto (θy > 0.2) iguala ou supera o IRM.
- "Só funciona com 25%" também não é rigoroso: 0.25 é apenas o valor por omissão (Tabela 2, linha tracejada na figura). O bom desempenho vale para todo o regime θy > 0.2.
- A variante "falha com ruído baixo" é a correta.

## Onde está no artigo

- **Figura 4** ("CMNIST with varying label noise θy"), painéis (a) Train accuracy e (b) Test accuracy, na **Secção 5.3 "Influence of the reference model"**.
- Página: não consegui confirmar o número da página porque o PDF não era acessível diretamente (o proxy bloqueou o arXiv e o PMLR para curl). O texto só foi lido com WebFetch, que não mostra quebras de página. A Figura 4 está depois da Tabela 2 e da Figura 3 e antes da Secção 6. Deve ficar perto da p. 8 do PDF ICML, mas confirma no PDF antes de pôr no slide.

## Regimes segundo a legenda da Figura 4

| Ruído θy | EIIL (referência ERM) | Citação |
|---|---|---|
| Baixo (< 0.1) | **Falha**; o ERM funciona bem | "where color is less predictive than shape at train time, ERM performs well and EIIL fails" |
| Médio (0.1 a 0.2) | Pior que o IRM, melhor que o ERM | "EIIL is worse than IRM but better than ERM" |
| Alto (> 0.2, incl. 0.25 por omissão) | Iguala ou supera o IRM sem ambientes feitos à mão | "matches or exceeds the test performance of IRM" |

Texto da Secção 5.3: "EIIL generalizes better than IRM with sufficiently high label noise θy > .2, but generalizes poorly under low label noise."

## Explicação dos autores

"This is precisely because ERM learns the color feature under high label noise, and the shape feature under low label noise."

Com ruído baixo, a forma é mais preditiva que a cor no treino, por isso o ERM aprende a forma, que é a característica invariante. Os ambientes que o EIIL infere a partir dos erros desse modelo deixam de isolar a correlação espúria da cor, e o IRM aplicado sobre eles não ajuda. Para confirmar, os autores usam como referência um preditor de cor codificado à mão (Φ_Color), "which does well across all settings of θy".

Ressalvas dos autores:
- "it is not a strict requirement that ERM fail completely in order for EIIL to succeed" (a propósito do Waterbirds)
- "how to effectively choose a reference model for EIIL in general" fica como questão em aberto

## Repo oficial

- `exps/cmnist_label_noise_sweep.sh` corre `exps/cmnist_with_specified_label_noise.sh` para θy ∈ {0.00, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45}.
- Cada nível corre 6 configurações com 10 restarts: ERM, IRM (ambientes feitos à mão), EIIL com referência ERM, EIIL com referência por cor (`--color_based`), Φ_Color sozinho e Grayscale.
- `notebooks/plot_cmnist_label_noise_sweep.ipynb` retira 0.40 e 0.45 ("less interesting to look at super high noise case"). A figura mostra portanto **0.00 a 0.35, de 0.05 em 0.05**.
- Em `opt_env/irm_cmnist.py`, `--label_noise` tem 0.25 por omissão (tal como no artigo original do IRM).
- Nota: uma das leituras do PDF com WebFetch indicou um eixo de 0.10 a 0.30. Isso contradiz o notebook e a própria legenda, que fala de θy < 0.1, e deve ser um erro de extração.

## Frase para o slide (≤ 25 palavras)

"No CMNIST, o EIIL com referência ERM falha com ruído baixo (θy < 0.1), porque o ERM aprende a forma. Só iguala o IRM com θy > 0.2 (Fig. 4, Sec. 5.3)."

Citação curta (< 15 palavras): "ERM learns the color feature under high label noise, and the shape feature" (Sec. 5.3)
