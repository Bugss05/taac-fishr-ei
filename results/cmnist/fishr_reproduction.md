Reprodução do Fishr no Colored MNIST (setup do IRM, ruído 0.25, 10 corridas, script oficial
`external/fishr/coloredmnist/train_coloredmnist.py`, ambiente `environment-fishr.yml`).
Artigo: Tabela 2 do Fishr / README do repo oficial. Valores em %, média ± desvio-padrão.

| Método | Treino, artigo | Teste, artigo | Treino, nós | Teste, nós |
|---|---|---|---|---|
| ERM | 86.4 ± 0.2 | 14.0 ± 0.7 | 86.3 ± 0.2 | 14.1 ± 0.6 |
| IRM | 71.0 ± 0.5 | 65.6 ± 1.8 | 71.0 ± 0.5 | 65.7 ± 1.9 |
| V-REx | 71.7 ± 1.5 | 67.2 ± 1.5 | 71.7 ± 1.5 | 67.2 ± 1.6 |
| Fishr | 71.0 ± 0.9 | 69.5 ± 1.0 | 71.0 ± 0.9 | 69.4 ± 1.0 |

Todas as médias ficam dentro de um desvio-padrão do artigo.

Varrimento do EIIL a ruído 0.05 (repo oficial `ecreager/eiil`, 10 seeds, teste %):
ERM 77.1 ± 0.4, IRM com ambientes verdadeiros 87.0 ± 1.4, EIIL→IRM 39.8 ± 8.9.
Resultados por seed do Checkpoint 2 (inclui EIIL→Fishr): `results/cmnist/checkpoint2_sweep.csv`.
