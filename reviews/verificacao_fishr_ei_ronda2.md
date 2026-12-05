# Verificação independente do Fishr-EI, ronda 2 (5 dez 2026)

Versões verificadas: `shared/fishr_ei.py` (md5 d1222248…) e `theory/toy/lin.py` (md5 3c394b82…).
`cmnist/` não foi alterado.

## Veredito final: PASSA

Todas as correções pedidas na ronda 1 estão no código e foram testadas. Ficam duas notas menores
que não impedem a integração (ver o fim).

## Confirmação de cada correção

| # | Correção | Onde | Verificado |
|---|---|---|---|
| 1 | Melhor recomeço com tolerância relativa | fishr_ei.py:184 `obj > best[1] * (1.0 + 1e-12)` | Sim. Com g·1e-5 o resultado piorou em 0/60 casos (antes 36/60). O teste novo `test_small_scale_gradients_same_result` (20 casos, c = 1e-5 e c = 1/4795) dá a mesma divisão, o mesmo recomeço vencedor e o objetivo a escalar com c⁴ (rel 1e-6). |
| 1b | Deteção de descida relativa | fishr_ei.py:116 | Sim. Com obj = 0 não há falsos alarmes, porque ||D||² ≥ 0. |
| 2 | `lr` ignorado, documentado | fishr_ei.py:152-155 | Sim, a docstring manda correr a seleção com um só candidato. `--fishr-ei-lrs 0` é aceite pelo argparse (float) e o `lr=0.0` chega a `infer_envs` sem efeito. Fica como nota no PR, porque `cmnist/` não muda. |
| 3 | Identidade na docstring | fishr_ei.py:16-22 | Sim. Derivei à mão: ḡ_A − ḡ = π_B Δ e ḡ_B − ḡ = −π_A Δ, logo m_A − m_B = (v_A − v_B) + (π_B² − π_A²)Δ² = (v_A − v_B) + (π_B − π_A)Δ². Confirmei numericamente em 30 casos (`test_identity_round2_docstring`, v = variância populacional dentro do grupo). Também confirmei a consequência "anula-se em divisões equilibradas": dois grupos de 500 que só diferem na média dão objetivo 0. |
| 4 | Toy assume que não reproduz o CP2 | lin.py:3-6 | Sim. Os números são os mesmos da ronda 1 (0.882 a 0.906; erros 0.828 a 0.993; trivial 0.848) e batem com a docstring ("0.88 a 0.91"). |
| 5 | `error_split` com logits | fishr_ei.py:214-222 | Sim: fora de [0,1] corta em 0 e avisa; probabilidades e classes duras não avisam (`test_error_split_logits_handled`, que substitui o antigo `..._footgun`). |
| 6 | `n_restarts = 20` | fishr_ei.py:141 | Sim (`test_round2_defaults`). Na força bruta passou de 238 para 239/240 casos no ótimo global (pior razão 0.998), e a dispersão entre sementes passou de 0.016% para 0.0004%. O custo é aceitável: N=50 000, d=391 corre em 5.5 s (antes 4.7 s) e N=4 795, d=2 049 em 1.7 s. A memória não mudou: picos de 448 e 225 MiB. |
| 7 | u por produto matricial; u = 0 dá `converged=True` | fishr_ei.py:108-110 | Sim; o teste dos casos degenerados afirma agora `converged is True`. |

## Testes

`python -m pytest tests -q`: **39 passed, 0 failed**.
* Autor (`tests/test_fishr_ei.py`): 14/14.
* Verificador (`tests/verifier/test_verifier.py`): 25/25. Desde a ronda 1 houve três mudanças:
  `test_best_restart_is_scale_invariant` passa agora; `test_error_split_logits_footgun` foi
  substituído por `test_error_split_logits_handled`; e há três testes novos
  (`test_small_scale_gradients_same_result`, `test_identity_round2_docstring`,
  `test_round2_defaults`).

## Notas menores (não bloqueiam)

1. fishr_ei.py:169-170: ainda há o `if lr is not None: pass`, código morto. Basta `del lr`.
2. fishr_ei.py:218: fica uma ambiguidade residual em `error_split`. Logits que caiam todos em [0,1]
   são lidos como probabilidades e cortados em 0.5. Está documentada num teste. Para o Waterbirds,
   passar a classe prevista (0/1) ou probabilidades, nunca logits.

## Continua sem verificação (igual à ronda 1)

Dados reais do CMNIST e do Waterbirds (não há dados em `data/`), o toy original do CP2 e o
comportamento em GPU.
