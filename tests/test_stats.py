"""Testes do shared/stats.py. Correr: python -m pytest tests -q"""
import os
import sys
import warnings

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.stats import (family_of, gap_closed, gap_closed_table, holm, min_possible_p,  # noqa: E402
                          paired_wilcoxon_holm, success_rule, summary_ci, summary_table)

METHODS = ["true", "random", "erm_errors", "eiil", "fishr_ei"]


def make_df(n_seeds=10, settings=("default",), shifts=None, dataset="waterbirds", seed=0):
    """Um valor por (método, seed) = base + deslocamento do método + ruído por seed.
    O ruído por seed é partilhado entre métodos (emparelhamento real)."""
    shifts = shifts or {}
    rng = np.random.default_rng(seed)
    rows = []
    for s in settings:
        seed_noise = rng.normal(0, 0.02, n_seeds)
        for m in METHODS:
            for k in range(n_seeds):
                v = 0.6 + shifts.get(m, 0.0) + seed_noise[k] + rng.normal(0, 0.003)
                rows.append(dict(dataset=dataset, method=m, setting=s, seed=k,
                                 worst_group_acc=v, test_acc=v, partition_purity=0.8))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- Holm
def test_holm_known_values():
    # exemplo clássico: p = (0.01, 0.04, 0.03, 0.005), m = 4
    adj = holm([0.01, 0.04, 0.03, 0.005])
    assert np.allclose(adj, [0.03, 0.06, 0.06, 0.02])


def test_holm_monotone_capped_and_nan():
    adj = holm([0.5, 0.9, np.nan, 0.001])
    assert np.isnan(adj[2])
    assert np.isclose(adj[3], 0.003)       # 3 testes válidos: 3 * 0.001
    assert adj[1] >= adj[0] >= adj[3]      # monotonia pela ordem dos p
    assert np.all(adj[~np.isnan(adj)] <= 1.0)


def test_holm_single_test_unchanged():
    assert np.isclose(holm([0.03])[0], 0.03)


# ----------------------------------------------------------------------------- min p
def test_min_possible_p_five_vs_ten_seeds():
    assert min_possible_p(5) == pytest.approx(0.0625)   # nunca < 0.05
    assert min_possible_p(10) == pytest.approx(2 / 1024)


def test_five_seeds_cannot_be_significant_and_warns():
    df = make_df(n_seeds=5, shifts={"fishr_ei": 0.10})   # vence sempre as 5 seeds
    with pytest.warns(UserWarning, match="menor p possível"):
        res = paired_wilcoxon_holm(df)
    prim = res[res["family"] == "primary"]
    assert (prim["p"] >= 0.0625 - 1e-12).all()
    assert not prim["significant"].any()


def test_ten_seeds_can_be_significant_after_holm():
    df = make_df(n_seeds=10, shifts={"fishr_ei": 0.10})
    with warnings.catch_warnings():
        warnings.simplefilter("error")                  # com 10 seeds não pode avisar
        res = paired_wilcoxon_holm(df)
    prim = res[res["family"] == "primary"]
    assert len(prim) == 2
    assert prim["a_better"].all()
    assert success_rule(res).loc[0, "works"]


# ----------------------------------------------------------------------------- famílias
def test_family_of():
    assert family_of("fishr_ei", "eiil") == "primary"
    assert family_of("erm_errors", "fishr_ei") == "primary"
    assert family_of("fishr_ei", "true") == "secondary"
    assert family_of("eiil", "erm_errors") == "secondary"


def test_family_sizes_cmnist_and_waterbirds():
    cm = make_df(settings=("0.05", "0.1", "0.25"), dataset="cmnist")
    wb = make_df(dataset="waterbirds")
    res = paired_wilcoxon_holm(pd.concat([cm, wb], ignore_index=True))
    n_prim = res[res["family"] == "primary"].groupby("dataset").size()
    assert n_prim["cmnist"] == 6                       # 3 ruídos x 2
    assert n_prim["waterbirds"] == 2
    # secundária: C(5,2) - 2 = 8 pares por cenário
    n_sec = res[res["family"] == "secondary"].groupby("dataset").size()
    assert n_sec["cmnist"] == 8 * 3 and n_sec["waterbirds"] == 8


def test_holm_is_separate_per_family():
    """Os p da família secundária não podem alterar o p_holm da principal (nem vice-versa)."""
    df = make_df(shifts={"fishr_ei": 0.05, "true": 0.12, "eiil": 0.01})
    full = paired_wilcoxon_holm(df)
    only_primary = paired_wilcoxon_holm(df[df["method"].isin(["fishr_ei", "eiil", "erm_errors"])])
    a = full[full["family"] == "primary"].set_index(["a", "b"])["p_holm"]
    b = only_primary[only_primary["family"] == "primary"].set_index(["a", "b"])["p_holm"]
    assert np.allclose(a.loc[b.index], b)
    # e o p_holm da principal = Holm só sobre os 2 p da principal
    prim = full[full["family"] == "primary"]
    assert np.allclose(prim["p_holm"].to_numpy(), holm(prim["p"].to_numpy()))
    sec = full[full["family"] == "secondary"]
    assert np.allclose(sec["p_holm"].to_numpy(), holm(sec["p"].to_numpy()))


def test_holm_scope_is_dataset_across_settings():
    cm = make_df(settings=("0.05", "0.1", "0.25"), dataset="cmnist", shifts={"fishr_ei": 0.05})
    res = paired_wilcoxon_holm(cm)
    prim = res[res["family"] == "primary"]
    assert len(prim) == 6
    assert np.allclose(prim["p_holm"].to_numpy(), holm(prim["p"].to_numpy()))


def test_primary_direction_and_no_win_when_worse():
    df = make_df(shifts={"fishr_ei": -0.10})
    res = paired_wilcoxon_holm(df)
    prim = res[res["family"] == "primary"]
    assert (prim["a"] == "fishr_ei").all()             # 'a' é sempre o nosso método
    assert (prim["mean_diff"] < 0).all()
    assert not prim["a_better"].any()                  # significativo mas pior não é vitória
    assert not success_rule(res).loc[0, "works"]


def test_identical_methods_give_p_one():
    df = make_df()
    df.loc[df["method"] == "eiil", "worst_group_acc"] = df.loc[
        df["method"] == "fishr_ei", "worst_group_acc"].to_numpy()
    res = paired_wilcoxon_holm(df)
    row = res[(res["a"] == "fishr_ei") & (res["b"] == "eiil")].iloc[0]
    assert row["p"] == 1.0 and not row["significant"]


def test_failed_seed_is_dropped_from_pair_not_from_table():
    df = make_df()
    df.loc[(df["method"] == "eiil") & (df["seed"] == 3), "worst_group_acc"] = np.nan
    res = paired_wilcoxon_holm(df)
    row = res[(res["a"] == "fishr_ei") & (res["b"] == "eiil")].iloc[0]
    assert row["n"] == 9


# ----------------------------------------------------------------------------- IC e G
def test_summary_ci_matches_manual():
    x = np.array([0.60, 0.62, 0.58, 0.64, 0.61])
    s = summary_ci(x)
    half = 2.7764451 * x.std(ddof=1) / np.sqrt(5)      # t(0.975, 4)
    assert s["mean"] == pytest.approx(x.mean())
    assert s["half_width"] == pytest.approx(half, rel=1e-6)
    assert summary_ci([0.5])["ci_low"] != summary_ci([0.5])["ci_low"]   # NaN com n=1


def test_summary_table_columns():
    t = summary_table(make_df())
    assert {"worst_group_acc_mean", "worst_group_acc_ci", "partition_purity_mean"} <= set(t.columns)
    assert len(t) == len(METHODS)


def test_gap_closed():
    assert gap_closed(0.70, 0.60, 0.80) == pytest.approx(0.5)
    assert gap_closed(0.60, 0.60, 0.80) == pytest.approx(0.0)
    assert gap_closed(0.80, 0.60, 0.80) == pytest.approx(1.0)
    assert gap_closed(0.90, 0.60, 0.80) == pytest.approx(1.5)         # pode passar o teto
    assert np.isnan(gap_closed(0.7, 0.6, 0.6))                        # teto = chão
    assert np.allclose(gap_closed([0.7, 0.8], 0.6, 0.8), [0.5, 1.0])


def test_gap_closed_table_has_ci_and_skips_endpoints():
    df = make_df(shifts={"true": 0.10, "fishr_ei": 0.05})
    t = gap_closed_table(df, n_boot=200)
    assert set(t["method"]) == {"erm_errors", "eiil", "fishr_ei"}
    g = t.set_index("method").loc["fishr_ei"]
    assert 0.3 < g["G"] < 0.7
    assert g["G_ci_low"] <= g["G"] <= g["G_ci_high"]
