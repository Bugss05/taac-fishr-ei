# Especificação do Fishr-EI (fonte: guia de estudo do grupo e plano da fase final)

## Formulação (versão centrada, a proposta)
Fase 0: ERM de referência treinado e congelado. Para cada exemplo i, g_i = gradiente da perda (BCE) do exemplo i em ordem aos pesos da última camada (com viés). Para logística: g_i = (p_i - y_i) [z_i, 1].
Fase 1 (inferência, maximização):
  ḡ = média dos g_i de TODOS os N exemplos
  h_i = (g_i - ḡ)^{⊙2}  (coordenada a coordenada)
  h̄ = média dos h_i;  h̃_i = h_i - h̄  (logo Σ_i h̃_i = 0)
  D(q) = (1/N) Σ q_i h̃_i - (1/N) Σ (1-q_i) h̃_i = (2/N) Σ q_i h̃_i
  q* = argmax_{q ∈ {0,1}^N} ||D(q)||²
  Propriedades afirmadas: tudo num grupo dá D=0; ||D(q)||² é convexa em q (logo o máximo no cubo é um vértice 0/1);
  procura: para u fixo o melhor A é {i : uᵀh̃_i > 0}; alterna-se u ← Σ_{i∈A} h̃_i até convergir, com vários recomeços.
Fase 2: treinar Fishr de raiz com os 2 ambientes inferidos (fora do âmbito deste ficheiro).

## Interface pedida (plano da fase final)
Ficheiro shared/fishr_ei.py, só numpy/torch, independente do modelo:
- infer_envs(grads, y, n_steps, lr, seed): recebe gradientes por exemplo da última camada (n × d) e devolve q ∈ [0,1]^n e a divisão dura.
- error_split(pred, y): divisão acertos vs erros do ERM de referência (tipo JTT).
- partition_purity(split, true_env): pureza da partição contra os ambientes/grupos verdadeiros.
Quem chama: cmnist/splits.py (branch atual), funções fishr_ei_split, erm_errors_split, partition_purity, _as_hard, make_split;
e cmnist/select_inference.py (escolha de n_steps, lr só na validação). Waterbirds (Diogo) vai usar o mesmo ficheiro com d = 2049 (features ResNet-50 + viés), 4 grupos (pássaro × fundo).
Métrica de sucesso no toy (Checkpoint 2, toy original perdido): pureza 0.925 a 0.943 em ruído 0.05 a 0.25, com trivial 0.85; divisão pelos erros 0.909 a 0.996.
