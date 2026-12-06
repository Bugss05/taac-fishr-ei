"""Testes do shared/fishr_ei.py (autor). Correr: python -m pytest tests -q"""
import os
import sys
import warnings

import numpy as np
import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
from shared.fishr_ei import (centered_contributions, error_split, fishr_ei_objective,  # noqa: E402
                             infer_envs, partition_purity, spurious_agreement)


def two_variance_groups(n_a=600, n_b=1400, d=20, scale_a=3.0, seed=0):
    """Mesma média (zero), variâncias diferentes em metade das coordenadas."""
    rng = np.random.default_rng(seed)
    ga = rng.standard_normal((n_a, d))
    ga[:, : d // 2] *= scale_a
    gb = rng.standard_normal((n_b, d))
    g = np.vstack([ga, gb])
    truth = np.r_[np.ones(n_a), np.zeros(n_b)].astype(np.int8)
    perm = rng.permutation(len(g))
    return g[perm], truth[perm]


def test_centering_sums_to_zero():
    g = np.random.default_rng(1).standard_normal((500, 7))
    h = centered_contributions(g)
    assert h.shape == (500, 7)
    np.testing.assert_allclose(h.sum(axis=0), 0, atol=1e-9)


def test_all_in_one_group_gives_zero():
    g = np.random.default_rng(2).standard_normal((300, 5))
    h = centered_contributions(g)
    assert fishr_ei_objective(h, np.ones(300)) == pytest.approx(0, abs=1e-20)
    assert fishr_ei_objective(h, np.zeros(300)) == 0


def test_label_swap_symmetry():
    g = np.random.default_rng(3).standard_normal((400, 6))
    h = centered_contributions(g)
    q = (np.random.default_rng(4).random(400) > 0.3).astype(float)
    assert fishr_ei_objective(h, q) == pytest.approx(fishr_ei_objective(h, 1 - q), rel=1e-12)


def test_recovers_variance_groups_with_equal_means():
    g, truth = two_variance_groups()
    q, split = infer_envs(g, None, n_steps=100, seed=0)
    assert partition_purity(split, truth) > 0.9
    assert set(np.unique(q)) <= {0.0, 1.0}
    assert split.dtype == np.int8


def test_beats_random_splits():
    g, _ = two_variance_groups(seed=5)
    h = centered_contributions(g)
    _, split = infer_envs(g, n_steps=100, seed=0)
    best = fishr_ei_objective(h, split)
    rng = np.random.default_rng(0)
    rand = [fishr_ei_objective(h, rng.random(len(g)) > 0.5) for _ in range(200)]
    assert best > max(rand)


def test_no_structure_does_not_find_a_real_group():
    g = np.random.default_rng(6).standard_normal((2000, 10))
    truth = (np.random.default_rng(7).random(2000) > 0.5).astype(np.int8)
    _, split = infer_envs(g, n_steps=100, seed=0)
    assert partition_purity(split, truth) < 0.6


def test_deterministic_given_seed():
    g, _ = two_variance_groups(seed=8)
    a = infer_envs(g, n_steps=50, seed=3)[1]
    b = infer_envs(g, n_steps=50, seed=3)[1]
    np.testing.assert_array_equal(a, b)


def test_permutation_equivariant():
    g, _ = two_variance_groups(seed=9)
    perm = np.random.default_rng(0).permutation(len(g))
    _, s1, i1 = infer_envs(g, n_steps=100, seed=0, return_info=True)
    _, s2, i2 = infer_envs(g[perm], n_steps=100, seed=0, return_info=True)
    assert i1["objective"] == pytest.approx(i2["objective"], rel=1e-9)
    assert partition_purity(s1[perm], s2) == pytest.approx(1.0)


def test_ascent_is_monotone():
    from shared.fishr_ei import _ascent
    g, _ = two_variance_groups(seed=10)
    h = centered_contributions(g)
    a = np.random.default_rng(0).random(len(g)) > 0.5
    prev = fishr_ei_objective(h, a)
    for _ in range(10):
        a, obj, _, conv = _ascent(h, a, 1)
        assert obj >= prev - 1e-12
        prev = obj
        if conv:
            break


def test_lr_is_ignored_and_torch_like_input_ok():
    g, _ = two_variance_groups(seed=11)
    a = infer_envs(g, n_steps=50, lr=1e-3, seed=0)[1]
    b = infer_envs(g.astype(np.float32), n_steps=50, lr=1e-2, seed=0)[1]
    assert partition_purity(a, b) == pytest.approx(1.0)


def test_collapse_warning():
    rng = np.random.default_rng(12)
    g = rng.standard_normal((1000, 4))
    g[:10] *= 50  # 1% dos exemplos com variância enorme
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        infer_envs(g, n_steps=100, seed=0)
    assert any("colapso" in str(x.message) for x in w)


def test_bad_inputs():
    with pytest.raises(ValueError):
        infer_envs(np.zeros(10), n_steps=5)
    with pytest.raises(ValueError):
        infer_envs(np.full((5, 2), np.nan), n_steps=5)
    with pytest.raises(ValueError):
        partition_purity([0, 1, 2], [0, 1, 1])


def test_error_split_and_purity():
    y = np.array([0, 1, 1, 0, 1])
    pred = np.array([0, 1, 0, 1, 1])
    np.testing.assert_array_equal(error_split(pred, y), [0, 0, 1, 1, 0])
    probs = np.array([0.1, 0.9, 0.2, 0.7, 0.6])
    np.testing.assert_array_equal(error_split(probs, y), [0, 0, 1, 1, 0])
    assert partition_purity([1, 1, 0, 0], [0, 0, 1, 1]) == 1.0
    assert partition_purity([1, 0, 1, 0], [1, 1, 0, 0]) == 0.5
    np.testing.assert_array_equal(spurious_agreement([0, 1, 1], [0, 0, 1]), [1, 0, 1])


def test_compatible_with_cmnist_splits():
    pytest.importorskip("torch")
    if not os.path.exists(os.path.join(ROOT, "cmnist", "splits.py")):
        pytest.skip("cmnist/splits.py só existe no branch pessoa-b/fase-final")
    sys.path.insert(0, os.path.join(ROOT, "cmnist"))
    import splits  # noqa: E402
    g, truth = two_variance_groups(seed=13)
    n = len(g)
    ref = {"grads": g.astype(np.float32), "y": truth.copy(), "pred": truth.copy(),
           "true_env": truth.copy(), "logits": np.zeros(n, np.float32)}
    assert splits.shared_available()
    s = splits.make_split("fishr_ei", ref, seed=0,
                          inference_hp={"fishr_ei": {"n_steps": 50, "lr": 1e-3}})
    assert s.dtype == np.int8 and s.shape == (n,)
    e = splits.make_split("erm_errors", ref, seed=0)
    assert e.sum() == 0
    assert 0.5 <= splits.partition_purity(s, truth) <= 1.0
