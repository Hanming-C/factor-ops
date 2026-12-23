"""对时间轴的单变量回归算子（Qlib 的 Slope / Resi / Rsquare 口径）与手算对照。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_ops.codegen import RUNTIME, to_python
from factor_ops.expr import evaluate
from factor_ops.panel import Context


def panel(values, codes=None):
    values = np.asarray(values, dtype="float64")
    codes = codes or ["A"] * len(values)
    return pd.DataFrame({
        "date": pd.bdate_range("2022-01-03", periods=len(values)),
        "code": codes,
        "close": values,
        "returns": values / 100.0,
    })


def last(series):
    return float(series.iloc[-1])


def generated(expression, data):
    namespace = {}
    exec(RUNTIME + to_python(expression), namespace)
    return namespace["compute"](data)


def test_slope_matches_polyfit():
    values = np.array([5.0, 4.0, 6.0, 9.0, 13.0, 18.0, 24.0])
    data = panel(values)
    window = 5
    expected = float(np.polyfit(np.arange(1, window + 1), values[-window:], 1)[0])
    assert last(evaluate("ts_slope(close, 5)", Context(data))) == pytest.approx(expected)
    assert last(generated("ts_slope(close, 5)", data)) == pytest.approx(expected)


def test_resi_is_last_point_residual():
    values = np.array([1.0, 2.0, 4.0, 8.0, 16.0, 20.0])
    data = panel(values)
    window = 5
    fit = np.polyfit(np.arange(1, window + 1), values[-window:], 1)
    expected = float(values[-1] - np.polyval(fit, window))
    assert last(evaluate("ts_resi(close, 5)", Context(data))) == pytest.approx(expected)
    assert last(generated("ts_resi(close, 5)", data)) == pytest.approx(expected)


def test_rsquare_matches_definition():
    values = np.array([3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0])
    data = panel(values)
    window = 6
    y = values[-window:]
    fit = np.polyfit(np.arange(1, window + 1), y, 1)
    residual = y - np.polyval(fit, np.arange(1, window + 1))
    expected = 1.0 - (residual ** 2).sum() / ((y - y.mean()) ** 2).sum()
    assert last(evaluate("ts_rsquare(close, 6)", Context(data))) == pytest.approx(expected)
    assert last(generated("ts_rsquare(close, 6)", data)) == pytest.approx(expected)


def test_perfect_line_has_full_rsquare_and_zero_resi():
    # 完美直线：slope 就是斜率本身，R²=1，最新点残差 0
    values = 2.0 + 3.0 * np.arange(1.0, 21.0)
    data = panel(values)
    assert last(evaluate("ts_slope(close, 10)", Context(data))) == pytest.approx(3.0)
    assert last(evaluate("ts_rsquare(close, 10)", Context(data))) == pytest.approx(1.0)
    assert last(evaluate("ts_resi(close, 10)", Context(data))) == pytest.approx(0.0, abs=1e-9)


def test_flat_series_gives_missing_rsquare():
    # 无波动：R² 与残差都没有意义，给缺失而不是 0
    data = panel([7.0] * 12)
    assert np.isnan(last(evaluate("ts_rsquare(close, 5)", Context(data))))
    assert last(evaluate("ts_resi(close, 5)", Context(data))) == pytest.approx(0.0)


def test_window_warmup_and_grouping():
    values = np.arange(1.0, 13.0)
    two = np.concatenate([values, values * 2])
    data = panel(two, codes=["A"] * 12 + ["B"] * 12)
    result = evaluate("ts_slope(close, 4)", Context(data))
    assert result.iloc[:3].isna().all() and result.iloc[12:15].isna().all()
    # 两只股票各自回归，互不混窗
    assert not np.isclose(last(result.iloc[:12]), last(result.iloc[12:]))


def test_alias_and_codegen_parity_on_random_panel():
    rng = np.random.default_rng(6)
    values = rng.normal(size=60).cumsum() + 40
    data = panel(values)
    for expression in ("Slope(close, 20)", "Resi(close, 20)", "Rsquare(close, 20)"):
        expected = evaluate(expression, Context(data))
        actual = generated(expression, data)
        np.testing.assert_array_equal(actual.isna().to_numpy(), expected.isna().to_numpy())
        np.testing.assert_allclose(actual.to_numpy(), expected.to_numpy(), rtol=1e-10, atol=1e-12)
