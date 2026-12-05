"""EIIL (Creager et al., ICML 2021) sobre os gradientes por exemplo da última camada.

Passo 2 do EIIL (ecreager/eiil, opt_utils.split_data_opt): aprender atribuições suaves
w_i = sigmoid(env_w_i) que MAXIMIZAM a penalização do IRMv1 média entre os dois ambientes,

    pen_a = ( mean_i w_i      * d l_i / d s )^2        pen_b = ( mean_i (1 - w_i) * d l_i / d s )^2
    max_w  (pen_a + pen_b) / 2,                         s = escala do logit (s = 1)

Num classificador logístico d l_i / d s = (p_i - y_i) * logit_i = g_i . theta, com g_i o gradiente
por exemplo (n x (d+1)) guardado por reference.py e theta = [w, b]. Por isso o EIIL corre
diretamente sobre os gradientes e nunca precisa das features. Optimizador, inicialização
(env_w ~ N(0,1)) e corte em 0.5 iguais ao repo oficial; os passos e o lr são hiperparâmetros
da inferência (escolhidos na validação, ver run_grid.py).
"""
import numpy as np
import torch


def eiil_split(grads, theta, n_steps=10000, lr=1e-3, seed=0, device=None):
    """Devolve (split int8 em {0,1}, objetivo final). split = 1 onde sigmoid(env_w) > 0.5."""
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    g = torch.as_tensor(np.asarray(grads), dtype=torch.float32, device=device)
    th = torch.as_tensor(np.asarray(theta), dtype=torch.float32, device=device)
    s = g @ th                                          # d l_i / d scale, (N,)
    scale = s.abs().mean().clamp_min(1e-12)             # só para condicionamento numérico; o
    s = s / scale                                       # argmax não muda (Adam é invariante)
    gen = torch.Generator(device=device).manual_seed(int(seed))
    env_w = torch.randn(s.shape[0], generator=gen, device=device).requires_grad_()
    opt = torch.optim.Adam([env_w], lr=lr)
    for _ in range(int(n_steps)):
        w = env_w.sigmoid()
        obj = ((w * s).mean() ** 2 + ((1 - w) * s).mean() ** 2) / 2
        opt.zero_grad()
        (-obj).backward()
        opt.step()
    with torch.no_grad():
        w = env_w.sigmoid()
        obj = float((((w * s).mean() ** 2 + ((1 - w) * s).mean() ** 2) / 2).item())
        split = (w > 0.5).cpu().numpy().astype(np.int8)
    return split, obj
