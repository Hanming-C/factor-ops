"""新增算子的口径测试：每个算子都对照一份独立算法，而不是复制实现。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ashare_ops import compute, describe, make_factor
from ashare_ops.expr import ExprError


def panel(values, codes=None):
    values = np.asarray(values, dtype="float64")
    codes = codes or ["A"] * len(values)
    return pd.DataFrame({
        "date": pd.bdate_range("2022-01-03", periods=len(values)),
        "code": codes,
        "close": values,
        "open": values[::-1].copy(),
        "returns": values / 100.0,
    })


def last(series):
    return float(series.iloc[-1])


def test_pow_and_signed_power():
    data = panel([-4.0, -1.0, 0.0, 4.0, 9.0])
    assert np.allclose(compute(data, "pow(close, 2)"), data["close"] ** 2)
    # 负数开方在实数域无定义，给缺失而不是 NaN 噪声或复数
    assert np.isnan(compute(data, "pow(close, 0.5)").iloc[0])
    signed = compute(data, "signed_power(close, 0.5)")
    assert np.isclose(signed.iloc[0], -2.0) and np.isclose(signed.iloc[3], 2.0)
    assert np.isclose(signed.iloc[4], 3.0)


def test_ema_matches_recursion():
    data = panel([1.0, 2.0, 3.0, 4.0, 5.0])
    alpha = 2 / (3 + 1)
    expected = 1.0
    for value in [2.0, 3.0, 4.0, 5.0]:
        expected = alpha * value + (1 - alpha) * expected
    assert np.isclose(last(compute(data, "ema(close, 3)")), expected)
    # 不满窗也出值：ema 不是等权均值
    assert compute(data, "ema(close, 3)").notna().all()


def test_sma_matches_recursion_and_degenerates():
    data = panel([1.0, 2.0, 4.0, 8.0, 16.0])
    ratio = 2 / 5
    expected = 1.0
    for value in [2.0, 4.0, 8.0, 16.0]:
        expected = (2 * value + (5 - 2) * expected) / 5
    assert np.isclose(last(compute(data, "sma(close, 5, 2)")), expected)
    # m=d 时权重全给当日，退化为原序列
    assert np.allclose(compute(data, "sma(close, 5, 5)"), data["close"])
    with pytest.raises(ExprError):
        compute(data, "sma(close, 5, 9)")


def test_ts_quantile_matches_median_at_half():
    rng = np.random.default_rng(7)
    data = panel(rng.normal(size=60).cumsum())
    assert np.allclose(
        compute(data, "ts_quantile(close, 20, 0.5)").dropna(),
        compute(data, "ts_median(close, 20)").dropna(),
    )
    low = compute(data, "ts_quantile(close, 20, 0.2)").dropna()
    assert (low <= compute(data, "ts_median(close, 20)").dropna()).all()


def test_ts_argmax_and_argmin_positions():
    # 5 个观测的窗口：最大值在倒数第 2 行 → 距当日 1 行；最小值在最早一行 → 4 行
    data = panel([1.0, 5.0, 3.0, 9.0, 7.0])
    assert last(compute(data, "ts_argmax(close, 5)")) == 1.0
    assert last(compute(data, "ts_argmin(close, 5)")) == 4.0
    # 当日即极值时为 0
    assert last(compute(panel([1.0, 2.0, 3.0]), "ts_argmax(close, 3)")) == 0.0
    assert last(compute(panel([3.0, 2.0, 1.0]), "ts_argmin(close, 3)")) == 0.0


def test_ols_rsquare_matches_lstsq():
    rng = np.random.default_rng(11)
    x = rng.normal(size=40)
    y = 3.0 * x + rng.normal(size=40) * 0.5
    data = pd.DataFrame({
        "date": pd.bdate_range("2022-01-03", periods=40),
        "code": "A",
        "close": y,
        "open": x,
        "returns": y,
    })
    data = data.rename(columns={"open": "index_returns"})
    got = last(compute(data, "ols_rsquare(returns, index_returns, 40)"))
    design = np.column_stack([np.ones(40), x])
    beta, *_ = np.linalg.lstsq(design, y, rcond=None)
    residual = y - design @ beta
    total = ((y - y.mean()) ** 2).sum()
    assert np.isclose(got, 1.0 - (residual ** 2).sum() / total, atol=1e-10)
    # 与相关系数平方一致（带截距时）
    corr = np.corrcoef(x, y)[0, 1]
    assert np.isclose(got, corr ** 2, atol=1e-10)


def test_if_else_and_comparisons():
    data = panel([1.0, 2.0, 3.0, 4.0])
    # open 是 close 的倒序，逐行比较一半为真
    chosen = compute(data, "if_else(close > open, close, open)")
    assert np.allclose(chosen, np.maximum(data["close"], data["open"]))
    assert np.allclose(compute(data, "greater(close, open)"), (data["close"] > data["open"]).astype(float))
    assert np.allclose(compute(data, "less(close, open)"), (data["close"] < data["open"]).astype(float))
    # 比较结果可直接参与算术
    assert np.allclose(
        compute(data, "(close > open) * close"),
        (data["close"] > data["open"]).astype(float) * data["close"],
    )


def test_comparison_propagates_missing():
    data = panel([1.0, np.nan, 3.0])
    assert np.isnan(compute(data, "greater(close, 2)").iloc[1])
    assert np.isnan(compute(data, "if_else(close > 2, 1, 0)").iloc[1])


def test_ts_var_is_std_squared():
    rng = np.random.default_rng(3)
    data = panel(rng.normal(size=80))
    assert np.allclose(
        compute(data, "ts_var(close, 20)").dropna(),
        compute(data, "ts_std(close, 20)").dropna() ** 2,
    )
    assert np.allclose(
        compute(data, "ts_var(close, 20, 1)").dropna(),
        compute(data, "ts_std(close, 20, 1)").dropna() ** 2,
    )


def _moments(values):
    centred = values - values.mean()
    m2 = (centred ** 2).mean()
    m3 = (centred ** 3).mean()
    m4 = (centred ** 4).mean()
    return m2, m3, m4


def test_ts_skew_and_kurt_match_unbiased_formulas():
    rng = np.random.default_rng(5)
    values = rng.normal(size=30) ** 3
    data = panel(values)
    m2, m3, m4 = _moments(values)
    g1 = m3 / m2 ** 1.5
    unbiased_skew = g1 * np.sqrt(30 * 29) / 28
    g2 = m4 / m2 ** 2 - 3
    unbiased_kurt = ((31 * g2) + 6) * 29 / (28 * 27)
    assert np.isclose(last(compute(data, "ts_skew(close, 30)")), unbiased_skew, atol=1e-10)
    assert np.isclose(last(compute(data, "ts_kurt(close, 30)")), unbiased_kurt, atol=1e-10)


def test_new_operators_declare_windows():
    for name in ("ema", "sma", "ts_quantile", "ts_argmax", "ts_argmin", "ts_var", "ts_skew", "ts_kurt"):
        assert describe(name)["window_rule"]
        compute = make_factor(describe(name)["example"])
        assert callable(compute)


def test_aliases_resolve_to_same_implementation():
    data = panel(np.arange(1.0, 41.0))
    pairs = [
        ("Ref(close, 1)", "delay(close, 1)"),
        ("Mean(close, 5)", "ts_mean(close, 5)"),
        ("IdXmAx(close, 5)", "ts_argmax(close, 5)"),
        ("CsRank(close)", "rank(close)"),
        ("SignedPower(returns, 0.5)", "signed_power(returns, 0.5)"),
        ("Variance(returns, 5)", "ts_var(returns, 5)"),
    ]
    for left, right in pairs:
        assert np.allclose(compute(data, left).fillna(-9), compute(data, right).fillna(-9)), left


def test_sigmoid_matches_definition_and_survives_extremes():
    """sigmoid 就是 1/(1+e^-x)；正负大量级不能溢出成 inf（生成码要与引擎同值）。"""
    data = panel([-800.0, -1.0, 0.0, 1.0, 800.0])
    got = compute(data, "sigmoid(close)")
    expected = 1.0 / (1.0 + np.exp(-data["close"].to_numpy()))
    expected[0], expected[-1] = 0.0, 1.0          # 极端值按分段实现收敛到 0 / 1
    assert np.allclose(got, expected)
    assert np.isfinite(got).all(), "极端值不得产生 inf"
    # 单调：值越大输出越大
    assert got.is_monotonic_increasing
    # 大小写与别名都认识
    assert np.allclose(compute(data, "Sigmoid(close)"), got)
