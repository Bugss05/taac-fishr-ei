# Derivations

The mathematics behind sections 4 and 8 of the report (`notebooks/TAAC_FishrEI_final.ipynb`), kept here so that the report stays readable.

## Notation

$g_i$ is the gradient of example $i$ in the last layer of the frozen reference model, $\bar g$ its mean over the $N$ training examples, $h_i=(g_i-\bar g)^2$ coordinate by coordinate. A split $q\in\{0,1\}^N$ has group shares $\pi_1,\pi_0$, group means $\bar h_1,\bar h_0$ (of $h$) and $\bar g_1,\bar g_0$ (of $g$), and group variances $v_1,v_0$ (of $g$).

## 1. The criterion (section 4.3)

$$D(q) = 2\,\pi_1\,\pi_0\,(\bar h_1-\bar h_0), \qquad q^\star=\arg\max_{q}\|D(q)\|^2 .$$

* **No collapse.** If one group is empty, $\pi_1\pi_0=0$, so $\|D\|^2=0$, its minimum.
* **A hard split is optimal.** With $\tilde h_i=h_i-\bar h$ we have $D(q)=\tfrac{2}{N}\sum_i q_i\tilde h_i$, which is linear in $q$. So $\|D(q)\|^2$ is convex in $q$ and its maximum over $[0,1]^N$ is at a corner.
* **The search.** For a direction $u$, the best group is $\{i: u^\top\tilde h_i>0\}$; then set $u=\sum_{i\in\text{group}}\tilde h_i$ and repeat. The score never decreases. We keep the best of 20 starts.

**The illustration of section 4.2.** With gradients $(2,0),(0,2),(1,1),(1,1)$, $\bar g=(1,1)$ and $h=(1,1),(1,1),(0,0),(0,0)$. Splitting 2 against 2 gives $D=(0.5,0.5)$ and a score of 0.5.

## 2. How far it is from Fishr's penalty (section 4.4)

$h_i$ is centred on the global mean, Fishr's variance on each group's own mean. Since $\bar h_k = v_k + (\bar g_k-\bar g)^2$,

$$\bar h_1-\bar h_0 = (v_1-v_0) + (\pi_0-\pi_1)(\bar g_1-\bar g_0)^2 .$$

The first term is what Fishr penalises. The second is a first-order term that vanishes only when the groups have the same size.

## 3. Why the criterion reads the error (section 8.2)

For a logistic last layer, $g_i=(p_i-y_i)\,[z_i,1]$. Near the optimum $\bar g\approx 0$, so

$$h_i \approx g_i^2 = (p_i-y_i)^2\,[z_i^2,1],$$

the squared error times the squared features.

## 4. Why Fishr cannot learn the shape (section 8.3)

Take a model that uses only the shape, with confidence $c$ in its answer. In the bias coordinate its gradient is the error $p-y$, with size $1-c$ on a correct label and $c$ on a wrong one. If groups 1 and 0 have fractions $\rho_1$ and $\rho_0$ of wrong labels (and balanced classes), the gradient variances differ and

$$\text{Fishr penalty}(c) = \tfrac12\,(\rho_1-\rho_0)^2\,(2c-1)^2 .$$

It is zero only if $\rho_1=\rho_0$ (the same noise in both groups) or $c=\tfrac12$ (always "50/50"). On Fishr-EI's split of Colored MNIST at 5% noise, $\rho_1=0.32$ and $\rho_0=0.004$; with $c=0.95$ the penalty is about 0.042, which $\lambda\approx 9\cdot10^4$ turns into about 3,800.

The formula covers this one model. It shows that the model is blocked, not which alternative Fishr will choose.
