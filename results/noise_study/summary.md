# Estudo de ruído de etiqueta: resultados e testes (exploratório)

Métrica: worst-group de teste (binário) ou exatidão no domínio deixado de fora (DomainBed, média dos domínios por seed). Valores em %. Wilcoxon emparelhado por seed; Holm dentro de cada dataset.

## T1. Resultados por dataset e nível de ruído (média ± IC 95%; G = gap closed)

### PACS

| divisão | η = 0.00 | η = 0.10 | η = 0.25 |
|---|---|---|---|
| true | 64.7 ± 0.5 | 59.1 ± 1.0 | 58.5 ± 1.2 |
| random | 64.3 ± 0.7 | 59.7 ± 1.0 | 59.7 ± 1.5 |
| erm_errors | 66.0 ± 2.8 (G 3.58) | 48.7 ± 1.4 (G 17.96) | 46.2 ± 2.1 (G 10.81) |
| eiil | 63.4 ± 0.7 (G -1.72) | 48.1 ± 1.5 (G 18.88) | 40.4 ± 2.4 (G 15.39) |
| fishr_ei | 62.2 ± 0.7 (G -4.26) | 51.6 ± 1.2 (G 13.19) | 41.7 ± 2.0 (G 14.41) |
| erm | 64.0 ± 0.5 | 60.1 ± 0.7 | 61.2 ± 0.8 |

### celebA

| divisão | η = 0.00 | η = 0.05 | η = 0.10 | η = 0.25 |
|---|---|---|---|---|
| true | 53.3 ± 6.2 | 48.0 ± 5.9 | 48.3 ± 8.3 | 42.0 ± 6.8 |
| random | 42.7 ± 3.7 | 42.2 ± 6.2 | 43.9 ± 8.2 | 41.5 ± 8.7 |
| erm_errors | 15.2 ± 3.6 (G -2.60) | 11.5 ± 2.6 (G -5.31) | 12.1 ± 2.8 (G -7.33) | 27.9 ± 7.8 (G -27.74) |
| eiil | 18.9 ± 4.3 (G -2.26) | 14.9 ± 4.1 (G -4.73) | 14.2 ± 5.1 (G -6.86) | 27.2 ± 4.7 (G -29.16) |
| fishr_ei | 13.1 ± 4.6 (G -2.81) | 11.6 ± 2.9 (G -5.29) | 10.4 ± 2.8 (G -7.72) | 20.4 ± 5.3 (G -42.84) |
| erm | 46.2 ± 2.8 | 42.6 ± 3.9 | 40.7 ± 3.4 | 30.1 ± 3.9 |

### civilcomments

| divisão | η = 0.00 | η = 0.05 | η = 0.10 | η = 0.25 |
|---|---|---|---|---|
| true | 40.0 ± 1.6 | 34.5 ± 1.4 | 28.4 ± 2.0 | 25.9 ± 4.6 |
| random | 39.1 ± 1.6 | 33.5 ± 2.3 | 28.2 ± 2.5 | 26.0 ± 4.1 |
| erm_errors | 20.7 ± 2.7 (G -20.22) | 17.9 ± 1.9 (G -15.60) | 26.0 ± 5.1 (G -9.00) | 45.3 ± 5.7 (G -212.00) |
| eiil | 22.4 ± 4.0 (G -18.39) | 17.6 ± 1.8 (G -15.87) | 26.4 ± 2.3 (G -7.34) | 45.2 ± 5.5 (G -211.18) |
| fishr_ei | 21.6 ± 2.1 (G -19.21) | 18.5 ± 2.0 (G -15.00) | 19.2 ± 2.1 (G -36.53) | 34.4 ± 1.4 (G -92.44) |
| erm | 46.7 ± 1.5 | 42.3 ± 1.3 | 37.9 ± 1.7 | 24.7 ± 2.1 |

### waterbirds

| divisão | η = 0.00 | η = 0.05 | η = 0.10 | η = 0.25 |
|---|---|---|---|---|
| true | 69.6 ± 2.0 | 66.5 ± 1.7 | 66.3 ± 1.7 | 53.5 ± 4.6 |
| random | 66.7 ± 1.3 | 65.4 ± 2.5 | 65.6 ± 2.1 | 55.6 ± 5.2 |
| erm_errors | 66.6 ± 2.6 (G -0.02) | 59.2 ± 2.8 (G -5.48) | 55.7 ± 3.9 (G -15.41) | 50.7 ± 1.9 (G 2.33) |
| eiil | 68.1 ± 2.0 (G 0.49) | 58.0 ± 3.8 (G -6.56) | 56.1 ± 3.8 (G -14.77) | 49.0 ± 3.7 (G 3.15) |
| fishr_ei | 72.3 ± 0.9 (G 1.95) | 50.8 ± 3.4 (G -12.89) | 50.8 ± 3.4 (G -23.09) | 48.6 ± 3.5 (G 3.35) |
| erm | 60.8 ± 0.6 | 62.0 ± 2.3 | 63.8 ± 2.4 | 58.1 ± 4.2 |

## H1. Regra do Checkpoint 2: Fishr-EI bate EIIL e erm_errors (Holm p < 0.05)?

| dataset | ruído | comparação | diferença | vitórias | p Holm | cumpre? |
|---|---|---|---|---|---|---|
| PACS | 0.00 | fishr_ei vs eiil | -1.2 | 0/10 | 0.0117 | não |
| PACS | 0.00 | fishr_ei vs erm_errors | -3.8 | 0/10 | 0.0117 | não |
| PACS | 0.10 | fishr_ei vs eiil | +3.5 | 10/10 | 0.0117 | sim |
| PACS | 0.10 | fishr_ei vs erm_errors | +2.9 | 10/10 | 0.0117 | sim |
| PACS | 0.25 | fishr_ei vs eiil | +1.2 | 8/10 | 0.0488 | sim |
| PACS | 0.25 | fishr_ei vs erm_errors | -4.5 | 0/10 | 0.0117 | não |
| celebA | 0.00 | fishr_ei vs eiil | -5.8 | 4/10 | 0.672 | não |
| celebA | 0.00 | fishr_ei vs erm_errors | -2.2 | 3/10 | 1 | não |
| celebA | 0.05 | fishr_ei vs eiil | -3.2 | 3/10 | 1 | não |
| celebA | 0.05 | fishr_ei vs erm_errors | +0.1 | 4/10 | 1 | não |
| celebA | 0.10 | fishr_ei vs eiil | -3.7 | 3/10 | 0.801 | não |
| celebA | 0.10 | fishr_ei vs erm_errors | -1.7 | 4/10 | 1 | não |
| celebA | 0.25 | fishr_ei vs eiil | -6.7 | 3/10 | 0.672 | não |
| celebA | 0.25 | fishr_ei vs erm_errors | -7.4 | 2/10 | 0.672 | não |
| civilcomments | 0.00 | fishr_ei vs eiil | -0.8 | 4/10 | 1 | não |
| civilcomments | 0.00 | fishr_ei vs erm_errors | +0.9 | 5/10 | 1 | não |
| civilcomments | 0.05 | fishr_ei vs eiil | +0.9 | 5/10 | 1 | não |
| civilcomments | 0.05 | fishr_ei vs erm_errors | +0.6 | 4/10 | 1 | não |
| civilcomments | 0.10 | fishr_ei vs eiil | -7.1 | 0/10 | 0.0156 | não |
| civilcomments | 0.10 | fishr_ei vs erm_errors | -6.7 | 2/10 | 0.0977 | não |
| civilcomments | 0.25 | fishr_ei vs eiil | -10.8 | 1/10 | 0.041 | não |
| civilcomments | 0.25 | fishr_ei vs erm_errors | -10.9 | 2/10 | 0.0586 | não |
| waterbirds | 0.00 | fishr_ei vs eiil | +4.2 | 8/10 | 0.0391 | sim |
| waterbirds | 0.00 | fishr_ei vs erm_errors | +5.7 | 9/10 | 0.0293 | sim |
| waterbirds | 0.05 | fishr_ei vs eiil | -7.2 | 0/10 | 0.0156 | não |
| waterbirds | 0.05 | fishr_ei vs erm_errors | -8.4 | 0/10 | 0.0156 | não |
| waterbirds | 0.10 | fishr_ei vs eiil | -5.4 | 0/10 | 0.0156 | não |
| waterbirds | 0.10 | fishr_ei vs erm_errors | -4.9 | 2/10 | 0.0469 | não |
| waterbirds | 0.25 | fishr_ei vs eiil | -0.4 | 4/10 | 0.75 | não |
| waterbirds | 0.25 | fishr_ei vs erm_errors | -2.1 | 3/10 | 0.75 | não |

Veredito: PACS η = 0.00: não cumpre; PACS η = 0.10: CUMPRE; PACS η = 0.25: não cumpre; celebA η = 0.00: não cumpre; celebA η = 0.05: não cumpre; celebA η = 0.10: não cumpre; celebA η = 0.25: não cumpre; civilcomments η = 0.00: não cumpre; civilcomments η = 0.05: não cumpre; civilcomments η = 0.10: não cumpre; civilcomments η = 0.25: não cumpre; waterbirds η = 0.00: CUMPRE; waterbirds η = 0.05: não cumpre; waterbirds η = 0.10: não cumpre; waterbirds η = 0.25: não cumpre

## H2. Mecanismo: o grupo pequeno concentra as etiquetas trocadas?

| dataset | ruído | divisão | grupo pequeno | trocadas peq. | trocadas gr. | % das trocadas no peq. | p (gap > 0) |
|---|---|---|---|---|---|---|---|
| PACS | 0.10 | eiil | 0.109 | 0.740 | 0.023 | 80% | 0.000977 |
| PACS | 0.10 | erm_errors | 0.152 | 0.585 | 0.015 | 88% | 0.000977 |
| PACS | 0.10 | fishr_ei | 0.261 | 0.376 | 0.004 | 97% | 0.000977 |
| PACS | 0.10 | random | 0.500 | 0.101 | 0.101 | 50% | 0.577 |
| PACS | 0.25 | eiil | 0.250 | 0.862 | 0.051 | 85% | 0.000977 |
| PACS | 0.25 | erm_errors | 0.337 | 0.711 | 0.023 | 94% | 0.000977 |
| PACS | 0.25 | fishr_ei | 0.302 | 0.711 | 0.056 | 85% | 0.000977 |
| PACS | 0.25 | random | 0.500 | 0.253 | 0.254 | 50% | 0.722 |
| celebA | 0.05 | eiil | 0.113 | 0.408 | 0.004 | 93% | 0.000977 |
| celebA | 0.05 | erm_errors | 0.113 | 0.408 | 0.004 | 93% | 0.000977 |
| celebA | 0.05 | fishr_ei | 0.211 | 0.227 | 0.002 | 96% | 0.000977 |
| celebA | 0.05 | random | 0.500 | 0.050 | 0.050 | 50% | 0.246 |
| celebA | 0.05 | true | 0.321 | 0.050 | 0.050 | 32% | 0.385 |
| celebA | 0.10 | eiil | 0.153 | 0.608 | 0.008 | 93% | 0.000977 |
| celebA | 0.10 | erm_errors | 0.153 | 0.608 | 0.008 | 93% | 0.000977 |
| celebA | 0.10 | fishr_ei | 0.230 | 0.416 | 0.006 | 96% | 0.000977 |
| celebA | 0.10 | random | 0.500 | 0.100 | 0.100 | 50% | 0.188 |
| celebA | 0.10 | true | 0.321 | 0.100 | 0.100 | 32% | 0.348 |
| celebA | 0.25 | eiil | 0.283 | 0.819 | 0.026 | 93% | 0.000977 |
| celebA | 0.25 | erm_errors | 0.283 | 0.819 | 0.026 | 93% | 0.000977 |
| celebA | 0.25 | fishr_ei | 0.306 | 0.720 | 0.043 | 88% | 0.000977 |
| celebA | 0.25 | random | 0.500 | 0.251 | 0.250 | 50% | 0.312 |
| celebA | 0.25 | true | 0.321 | 0.250 | 0.251 | 32% | 0.577 |
| civilcomments | 0.05 | eiil | 0.152 | 0.290 | 0.007 | 88% | 0.000977 |
| civilcomments | 0.05 | erm_errors | 0.152 | 0.290 | 0.007 | 88% | 0.000977 |
| civilcomments | 0.05 | fishr_ei | 0.288 | 0.162 | 0.004 | 94% | 0.000977 |
| civilcomments | 0.05 | random | 0.500 | 0.050 | 0.050 | 50% | 0.539 |
| civilcomments | 0.05 | true | 0.341 | 0.050 | 0.050 | 34% | 0.312 |
| civilcomments | 0.10 | eiil | 0.187 | 0.474 | 0.014 | 89% | 0.000977 |
| civilcomments | 0.10 | erm_errors | 0.187 | 0.474 | 0.014 | 89% | 0.000977 |
| civilcomments | 0.10 | fishr_ei | 0.287 | 0.322 | 0.011 | 92% | 0.000977 |
| civilcomments | 0.10 | random | 0.500 | 0.100 | 0.100 | 50% | 0.161 |
| civilcomments | 0.10 | true | 0.341 | 0.100 | 0.100 | 34% | 0.577 |
| civilcomments | 0.25 | eiil | 0.302 | 0.739 | 0.038 | 89% | 0.000977 |
| civilcomments | 0.25 | erm_errors | 0.302 | 0.739 | 0.038 | 89% | 0.000977 |
| civilcomments | 0.25 | fishr_ei | 0.327 | 0.648 | 0.057 | 85% | 0.000977 |
| civilcomments | 0.25 | random | 0.500 | 0.250 | 0.250 | 50% | 0.51 |
| civilcomments | 0.25 | true | 0.341 | 0.250 | 0.250 | 34% | 0.312 |
| waterbirds | 0.05 | eiil | 0.053 | 0.739 | 0.012 | 77% | 0.000977 |
| waterbirds | 0.05 | erm_errors | 0.053 | 0.740 | 0.012 | 77% | 0.000977 |
| waterbirds | 0.05 | fishr_ei | 0.154 | 0.319 | 0.002 | 97% | 0.000977 |
| waterbirds | 0.05 | random | 0.500 | 0.052 | 0.050 | 51% | 0.0801 |
| waterbirds | 0.05 | true | 0.480 | 0.051 | 0.051 | 48% | 0.312 |
| waterbirds | 0.10 | eiil | 0.104 | 0.817 | 0.018 | 84% | 0.000977 |
| waterbirds | 0.10 | erm_errors | 0.104 | 0.817 | 0.018 | 84% | 0.000977 |
| waterbirds | 0.10 | fishr_ei | 0.198 | 0.497 | 0.004 | 97% | 0.000977 |
| waterbirds | 0.10 | random | 0.500 | 0.102 | 0.100 | 50% | 0.188 |
| waterbirds | 0.10 | true | 0.480 | 0.101 | 0.102 | 48% | 0.688 |
| waterbirds | 0.25 | eiil | 0.202 | 0.799 | 0.115 | 64% | 0.000977 |
| waterbirds | 0.25 | erm_errors | 0.202 | 0.799 | 0.115 | 64% | 0.000977 |
| waterbirds | 0.25 | fishr_ei | 0.312 | 0.652 | 0.073 | 80% | 0.000977 |
| waterbirds | 0.25 | random | 0.500 | 0.256 | 0.251 | 51% | 0.0654 |
| waterbirds | 0.25 | true | 0.480 | 0.256 | 0.251 | 49% | 0.278 |

## H3. A vantagem do Fishr-EI sobre random acompanha o gap de ruído? (Spearman, uma obs. por seed)

- gap de ruído (trocadas peq. − gr.): ρ = -0.02, p = 0.835 (n = 150)
- pureza contra o atalho: ρ = 0.08, p = 0.393 (n = 120)

## H4. O ruído tira a vantagem do Fishr-EI sobre random?

| dataset | vantagem a η baixo | vantagem a η alto | n | p |
|---|---|---|---|---|
| PACS | -2.1 (η = 0.00) | -18.1 (η = 0.25) | 10 | 0.00195 |
| celebA | -29.6 (η = 0.00) | -21.1 (η = 0.25) | 10 | 0.16 |
| civilcomments | -17.5 (η = 0.00) | +8.4 (η = 0.25) | 10 | 0.00195 |
| waterbirds | +5.7 (η = 0.00) | -7.0 (η = 0.25) | 10 | 0.00586 |

## S. Família secundária (tabela completa em S_secondary.csv)

16 de 120 comparações com Holm p < 0.05.
- PACS η = 0.00: true − eiil = +1.3 (p Holm 0.0469)
- PACS η = 0.00: true − fishr_ei = +2.5 (p Holm 0.0469)
- PACS η = 0.00: random − fishr_ei = +2.1 (p Holm 0.0469)
- PACS η = 0.10: true − erm_errors = +10.4 (p Holm 0.0469)
- PACS η = 0.10: true − eiil = +11.0 (p Holm 0.0469)
- PACS η = 0.10: true − fishr_ei = +7.5 (p Holm 0.0469)
- PACS η = 0.10: random − erm_errors = +11.0 (p Holm 0.0469)
- PACS η = 0.10: random − eiil = +11.6 (p Holm 0.0469)
- PACS η = 0.10: random − fishr_ei = +8.1 (p Holm 0.0469)
- PACS η = 0.25: true − erm_errors = +12.3 (p Holm 0.0469)
- PACS η = 0.25: true − eiil = +18.0 (p Holm 0.0469)
- PACS η = 0.25: true − fishr_ei = +16.8 (p Holm 0.0469)
- PACS η = 0.25: random − erm_errors = +13.6 (p Holm 0.0469)
- PACS η = 0.25: random − eiil = +19.3 (p Holm 0.0469)
- PACS η = 0.25: random − fishr_ei = +18.1 (p Holm 0.0469)
- PACS η = 0.25: erm_errors − eiil = +5.7 (p Holm 0.0469)

## X. XAI: árvore de profundidade 2 sobre (atributo espúrio, etiqueta)

| trabalho | divisão | raiz = atributo espúrio | raiz = etiqueta | fidelidade |
|---|---|---|---|---|
| celebA_noise0.00 | eiil | 7/10 | 3/10 | 0.84 |
| celebA_noise0.00 | erm_errors | 8/10 | 2/10 | 0.86 |
| celebA_noise0.00 | fishr_ei | 8/10 | 2/10 | 0.80 |
| celebA_noise0.00 | random | 0/10 | 10/10 | 0.88 |
| celebA_noise0.00 | true | 0/10 | 10/10 | 0.89 |
| celebA_noise0.05 | eiil | 4/10 | 6/10 | 0.71 |
| celebA_noise0.05 | erm_errors | 4/10 | 6/10 | 0.74 |
| celebA_noise0.05 | fishr_ei | 3/10 | 7/10 | 0.65 |
| celebA_noise0.05 | random | 0/10 | 10/10 | 0.86 |
| celebA_noise0.05 | true | 0/10 | 10/10 | 0.90 |
| celebA_noise0.10 | eiil | 7/10 | 3/10 | 0.68 |
| celebA_noise0.10 | erm_errors | 7/10 | 3/10 | 0.68 |
| celebA_noise0.10 | fishr_ei | 2/10 | 8/10 | 0.61 |
| celebA_noise0.10 | random | 0/10 | 10/10 | 0.82 |
| celebA_noise0.10 | true | 0/10 | 10/10 | 0.85 |
| celebA_noise0.25 | eiil | 3/10 | 7/10 | 0.61 |
| celebA_noise0.25 | erm_errors | 9/10 | 1/10 | 0.62 |
| celebA_noise0.25 | fishr_ei | 1/10 | 9/10 | 0.64 |
| celebA_noise0.25 | random | 1/10 | 9/10 | 0.76 |
| celebA_noise0.25 | true | 1/10 | 9/10 | 0.80 |
| civilcomments_noise0.00 | eiil | 9/10 | 1/10 | 0.73 |
| civilcomments_noise0.00 | erm_errors | 9/10 | 1/10 | 0.75 |
| civilcomments_noise0.00 | fishr_ei | 4/10 | 6/10 | 0.65 |
| civilcomments_noise0.00 | random | 0/10 | 10/10 | 0.91 |
| civilcomments_noise0.00 | true | 0/10 | 10/10 | 0.90 |
| civilcomments_noise0.05 | eiil | 3/10 | 7/10 | 0.75 |
| civilcomments_noise0.05 | erm_errors | 3/10 | 7/10 | 0.75 |
| civilcomments_noise0.05 | fishr_ei | 0/10 | 10/10 | 0.60 |
| civilcomments_noise0.05 | random | 0/10 | 10/10 | 0.93 |
| civilcomments_noise0.05 | true | 0/10 | 10/10 | 0.92 |
| civilcomments_noise0.10 | eiil | 5/10 | 5/10 | 0.66 |
| civilcomments_noise0.10 | erm_errors | 8/10 | 2/10 | 0.66 |
| civilcomments_noise0.10 | fishr_ei | 0/10 | 10/10 | 0.58 |
| civilcomments_noise0.10 | random | 0/10 | 10/10 | 0.94 |
| civilcomments_noise0.10 | true | 0/10 | 10/10 | 0.93 |
| civilcomments_noise0.25 | eiil | 3/10 | 7/10 | 0.58 |
| civilcomments_noise0.25 | erm_errors | 4/10 | 6/10 | 0.56 |
| civilcomments_noise0.25 | fishr_ei | 2/10 | 8/10 | 0.62 |
| civilcomments_noise0.25 | random | 1/10 | 9/10 | 0.84 |
| civilcomments_noise0.25 | true | 10/10 | 0/10 | 0.74 |
| waterbirds_noise0.00 | eiil | 0/10 | 10/10 | 0.83 |
| waterbirds_noise0.00 | erm_errors | 0/10 | 10/10 | 0.82 |
| waterbirds_noise0.00 | fishr_ei | 0/10 | 10/10 | 0.84 |
| waterbirds_noise0.00 | random | 0/10 | 10/10 | 0.83 |
| waterbirds_noise0.00 | true | 0/10 | 10/10 | 0.84 |
| waterbirds_noise0.05 | eiil | 1/10 | 9/10 | 0.70 |
| waterbirds_noise0.05 | erm_errors | 0/10 | 10/10 | 0.73 |
| waterbirds_noise0.05 | fishr_ei | 0/10 | 10/10 | 0.71 |
| waterbirds_noise0.05 | random | 0/10 | 10/10 | 0.81 |
| waterbirds_noise0.05 | true | 0/10 | 10/10 | 0.81 |
| waterbirds_noise0.10 | eiil | 0/10 | 10/10 | 0.67 |
| waterbirds_noise0.10 | erm_errors | 0/10 | 10/10 | 0.66 |
| waterbirds_noise0.10 | fishr_ei | 1/10 | 9/10 | 0.65 |
| waterbirds_noise0.10 | random | 0/10 | 10/10 | 0.81 |
| waterbirds_noise0.10 | true | 0/10 | 10/10 | 0.81 |
| waterbirds_noise0.25 | eiil | 3/10 | 7/10 | 0.58 |
| waterbirds_noise0.25 | erm_errors | 2/10 | 8/10 | 0.58 |
| waterbirds_noise0.25 | fishr_ei | 2/10 | 8/10 | 0.59 |
| waterbirds_noise0.25 | random | 2/10 | 8/10 | 0.69 |
| waterbirds_noise0.25 | true | 3/10 | 7/10 | 0.69 |

![métrica vs ruído](fig_metric_vs_noise.png)

![gap de ruído vs vantagem](fig_noise_gap_vs_advantage.png)

## Figuras do mecanismo (uma por trabalho)

![celebA_noise0.00](mechanism/celebA_noise0.00.png)
![celebA_noise0.05](mechanism/celebA_noise0.05.png)
![celebA_noise0.10](mechanism/celebA_noise0.10.png)
![celebA_noise0.25](mechanism/celebA_noise0.25.png)
![civilcomments_noise0.00](mechanism/civilcomments_noise0.00.png)
![civilcomments_noise0.05](mechanism/civilcomments_noise0.05.png)
![civilcomments_noise0.10](mechanism/civilcomments_noise0.10.png)
![civilcomments_noise0.25](mechanism/civilcomments_noise0.25.png)
![PACS_noise0.00](mechanism/PACS_noise0.00.png)
![PACS_noise0.10](mechanism/PACS_noise0.10.png)
![PACS_noise0.25](mechanism/PACS_noise0.25.png)
![waterbirds_noise0.00](mechanism/waterbirds_noise0.00.png)
![waterbirds_noise0.05](mechanism/waterbirds_noise0.05.png)
![waterbirds_noise0.10](mechanism/waterbirds_noise0.10.png)
![waterbirds_noise0.25](mechanism/waterbirds_noise0.25.png)

## Trabalhos incluídos

- celebA_noise0.00
- celebA_noise0.05
- celebA_noise0.10
- celebA_noise0.25
- civilcomments_noise0.00
- civilcomments_noise0.05
- civilcomments_noise0.10
- civilcomments_noise0.25
- PACS_noise0.00
- PACS_noise0.10
- PACS_noise0.25
- waterbirds_noise0.00
- waterbirds_noise0.05
- waterbirds_noise0.10
- waterbirds_noise0.25
