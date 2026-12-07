# Estudo de ruído de etiqueta (exploratório, posterior ao pré-registo)

Hipótese: o Fishr-EI funciona onde não há etiquetas trocadas, porque o critério de variância
também agrupa as etiquetas trocadas (no Colored MNIST o grupo pequeno junta-as e o Fishr colapsa).
Teste: o mesmo protocolo da grelha principal do Waterbirds em mais datasets, com ruído injetado
nas etiquetas de treino (η = 0, 0.05, 0.10, 0.25; validação e teste limpos).

| dataset | tipo | atalho | métrica |
|---|---|---|---|
| Waterbirds | imagens, binário | fundo | worst-group |
| CelebA | imagens, binário | género (loiro) | worst-group |
| CivilComments (WILDS) | texto, binário | menção de identidade (tóxico) | worst-group |
| PACS, VLCS (DomainBed, do artigo do Fishr) | imagens, 7 e 5 classes, 4 domínios | domínio | exatidão no domínio deixado de fora |

## Correr no Windows (ambiente conda `rocm`), por ordem
1. `noise_study\1_instalar.bat`: instala `requirements_noise.txt` e o `wilds` sem dependências (não toca no PyTorch ROCm).
2. `noise_study\2_preparar_datasets.bat`: descarrega e extrai as features (log em `logs\prepare.log`).
3. `noise_study\3_teste_rapido.bat`: o mesmo pipeline da noite com poucos exemplos e 2 seeds, 4 trabalhos em paralelo na GPU. Tem de acabar sem falhas.
4. `noise_study\4_correr_noite.bat`: 18 trabalhos por prioridade.

## O que cada trabalho faz (`run_job.py`)
ERM de referência com as etiquetas com ruído, 5 divisões (true, random, erm_errors, eiil, fishr_ei),
Fishr com a grelha λ × ℓ2 inteira treinada em paralelo na GPU (`trainer.py`, equivalente configuração
a configuração a `waterbirds/train_last_layer.train_one`), escolha na validação, 10 seeds.
Diagnóstico por divisão (etiquetas trocadas no grupo pequeno e no grande, pureza, concordância com
a divisão pelos erros) e figura do mecanismo (`mechanism.py`: resíduos, heatmap de h, penalização vs
confiança).

## Análises (`summarize.py`, refeito depois de cada trabalho)
T1 tabela com IC 95% e gap closed; H1 regra do Checkpoint 2 (Wilcoxon + Holm); H2 o grupo pequeno
concentra as trocadas?; H3 vantagem sobre random vs gap de ruído e vs pureza (Spearman); H4 o ruído
tira a vantagem?; família secundária; XAI por árvore de profundidade 2. Saída:
`results\noise_study\summary.md` e figuras.

## À prova de erros
Cada trabalho num processo próprio, com limite de tempo e até 2 repetições (retoma nas seeds feitas);
cada seed e cada divisão em try/except; escrita atómica; datasets sem features são saltados.
Logs: `logs\orchestrator.log`, `logs\status.json`, `logs\jobs\<trabalho>.log`, `results\noise_study\<trabalho>\run.log`.
