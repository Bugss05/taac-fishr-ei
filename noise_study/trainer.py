"""Fishr / ERM na última camada, com K configurações (lambda, l2) treinadas EM PARALELO na GPU.

Equivalente a waterbirds/train_last_layer.train_one, configuração a configuração:
  * mesma inicialização (torch.manual_seed(seed); w = 0.01*randn), igual para todas as K;
  * mesmas amostras por passo (gerador CPU com a seed), logo iguais para todas as K, como na
    versão sequencial (onde cada configuração recomeçava o gerador com a mesma seed);
  * mesma perda: média_e NLL_e + l2*||w||^2 + pw*pen, pw = 1 antes de `anneal`, lambda depois,
    perda dividida por pw quando pw > 1, otimizador reiniciado em `anneal`;
  * pen = média_e média_dim (v_e - v_médio)^2, v_e = variância por dimensão dos gradientes por
    exemplo (p - y) * [x, 1] dentro do ambiente e.
O Adam é elemento a elemento, por isso juntar as K perdas numa soma dá os mesmos passos que
treinar uma a uma (a menos de arredondamento). Ganho: ~K vezes mais rápido.

Binário: sigmoide (C = 1, como na grelha principal). Várias classes: softmax, gradientes
(p - onehot) ⊗ [x, 1] (C*(d+1) dimensões). Mais de 2 ambientes suportados (DomainBed: 3).
"""
import numpy as np
import torch
import torch.nn.functional as F

from noise_study.datasets import DEV


def _logits(X, W, b, C):
    if C == 1:
        return X @ W.T + b                              # (B, K)
    return torch.einsum("bd,kdc->kbc", X, W) + b[:, None, :]   # (K, B, C)


def _nll(logits, y, C):
    if C == 1:
        return F.binary_cross_entropy_with_logits(logits, y[:, None].expand_as(logits), reduction="none").mean(0)
    K, B, _ = logits.shape
    return F.cross_entropy(logits.reshape(K * B, C), y.repeat(K), reduction="none").view(K, B).mean(1)


def _env_var(X, y, W, b, C):
    """Variância por dimensão dos gradientes por exemplo, (K, dims)."""
    lg = _logits(X, W, b, C)
    if C == 1:
        r = (torch.sigmoid(lg) - y[:, None]).T                  # (K, B)
        g = torch.cat([r[:, :, None] * X[None], r[:, :, None]], dim=2)   # (K, B, d+1)
    else:
        r = torch.softmax(lg, -1) - F.one_hot(y, C).to(lg.dtype)[None]   # (K, B, C)
        g = torch.cat([r[..., None] * X[None, :, None, :], r[..., None]], dim=3)  # (K, B, C, d+1)
        g = g.reshape(g.shape[0], g.shape[1], -1)
    return g.var(dim=1, unbiased=False)


def fishr_penalty(vs):
    v = torch.stack(vs)                                         # (E, K, dims)
    return ((v - v.mean(0, keepdim=True)) ** 2).mean(dim=2).mean(dim=0)   # (K,)


def train_batched(X, y, env, lams, l2s, seed, steps=1000, anneal=300, bs=256, lr=1e-3, C=1,
                  method="fishr", use_penalty=True, log=None, log_every=250, tag=""):
    """Devolve (W, b, ok): W (K, d) ou (K, d, C); ok (K,) bool = sem NaN/inf."""
    K = len(lams)
    lam = torch.tensor(lams, dtype=torch.float32, device=DEV)
    l2 = torch.tensor(l2s, dtype=torch.float32, device=DEV)
    torch.manual_seed(seed)
    gen = torch.Generator(device="cpu").manual_seed(seed)
    d = X.shape[1]
    if C == 1:
        w0 = 0.01 * torch.randn(d, device=DEV)
        W = w0[None].repeat(K, 1).contiguous().requires_grad_()
        b = torch.zeros(K, device=DEV, requires_grad=True)
    else:
        w0 = 0.01 * torch.randn(d, C, device=DEV)
        W = w0[None].repeat(K, 1, 1).contiguous().requires_grad_()
        b = torch.zeros(K, C, device=DEV, requires_grad=True)
    opt = torch.optim.Adam([W, b], lr=lr)
    env_t = torch.as_tensor(np.asarray(env), device=DEV)
    envs_idx = [torch.where(env_t == e)[0] for e in torch.unique(env_t).tolist()]
    envs_idx = [e for e in envs_idx if len(e) > 0]
    n = len(y)
    for step in range(steps):
        if method == "erm":
            idx = torch.randint(0, n, (2 * bs,), generator=gen).to(DEV)
            loss_k = _nll(_logits(X[idx], W, b, C), y[idx], C)
            pen = torch.zeros(K, device=DEV)
            pw = torch.zeros(K, device=DEV)
        else:
            nlls, vs = [], []
            for ei in envs_idx:
                idx = ei[torch.randint(0, len(ei), (bs,), generator=gen).to(DEV)]
                nlls.append(_nll(_logits(X[idx], W, b, C), y[idx], C))
                if use_penalty:
                    vs.append(_env_var(X[idx], y[idx], W, b, C))
            loss_k = torch.stack(nlls).mean(0)
            pen = fishr_penalty(vs) if (use_penalty and len(vs) >= 2) else torch.zeros(K, device=DEV)
            pw = (lam if step >= anneal else torch.ones(K, device=DEV)) if use_penalty else torch.zeros(K, device=DEV)
            if step == anneal:
                opt = torch.optim.Adam([W, b], lr=lr)
        reg = (W ** 2).flatten(1).sum(1)
        total = loss_k + l2 * reg + pw * pen
        total = torch.where(pw > 1.0, total / pw.clamp_min(1.0), total)
        opt.zero_grad(set_to_none=True)
        total.sum().backward()
        opt.step()
        if log is not None and (step % log_every == 0 or step == steps - 1):
            with torch.no_grad():
                fin = torch.isfinite(total)
                log(f"    {tag} passo {step:4d}/{steps}  nll [{loss_k.min():.3f}, {loss_k.max():.3f}]  "
                    f"pen [{pen.min():.2e}, {pen.max():.2e}]  configs finitas {int(fin.sum())}/{K}")
    with torch.no_grad():
        ok = torch.isfinite(W.flatten(1)).all(1) & torch.isfinite(b.reshape(K, -1)).all(1)
    return W.detach(), b.detach(), ok.cpu().numpy()


@torch.no_grad()
def predict(X, W, b, C, batch=65536):
    """(K, N) int16 com a classe prevista por configuração."""
    out = []
    for s in range(0, X.shape[0], batch):
        lg = _logits(X[s:s + batch], W, b, C)
        out.append(((lg > 0).T if C == 1 else lg.argmax(-1)).to(torch.int16).cpu())
    return torch.cat(out, dim=1).numpy()


@torch.no_grad()
def per_example_grads(X, y, w, b, C):
    """Uma configuração: gradientes por exemplo (N, C*(d+1)) e theta tal que g_i·theta = d l_i/d escala."""
    if C == 1:
        r = (torch.sigmoid(X @ w + b) - y)[:, None]
        return torch.cat([r * X, r], dim=1), torch.cat([w, b.reshape(1)])
    lg = X @ w + b
    r = torch.softmax(lg, -1) - F.one_hot(y, C).to(lg.dtype)
    g = torch.cat([(r[:, :, None] * X[:, None, :]).reshape(X.shape[0], -1), r], dim=1)
    return g, torch.cat([w.T.reshape(-1), b])


@torch.no_grad()
def penalty_vs_temperature(X, y, w, b, C, env, temps):
    """Penalização Fishr (todas as dimensões) de um preditor fixo com os logits escalados por t."""
    env = np.asarray(env)
    out = []
    for t in temps:
        vs = []
        for e in np.unique(env):
            m = torch.as_tensor(env == e, device=DEV)
            Xe, ye = X[m], y[m]
            lg = t * (Xe @ w + b)
            if C == 1:
                r = (torch.sigmoid(lg) - ye)[:, None]
                g = torch.cat([r * Xe, r], dim=1)
            else:
                r = torch.softmax(lg, -1) - F.one_hot(ye, C).to(lg.dtype)
                g = torch.cat([(r[:, :, None] * Xe[:, None, :]).reshape(Xe.shape[0], -1), r], dim=1)
            vs.append(g.var(dim=0, unbiased=False))
        v = torch.stack(vs)
        out.append(float(((v - v.mean(0, keepdim=True)) ** 2).mean()))
    return np.array(out)
