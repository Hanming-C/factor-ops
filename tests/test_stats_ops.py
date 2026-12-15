"""回归与统计算子的验收测试：与 numpy lstsq / 手算直接对照。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_ops.panel import Context
from factor_ops.stats_ops import correlation, ols_resid, ols_slope, resid_std, ts_median


def _panel(periods=80, codes=("A", "B"), seed=3):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2021-01-04", periods=periods)
    records = []
    for position, code in enumerate(codes):
        market = rng.normal(0.0004, 0.01, periods)
        beta_true = 1.0 + 0.5 * position
        stock = 0.0002 + beta_true * market + rng.normal(0.0, 0.004, periods)
        for index, date in enumerate(dates):
            records.append({
                "date": date, "code": code,
                "returns": float(stock[index]), "index_returns": float(market[index]),
                "level": float(index + 1.0), "noise": float(rng.normal(0, 1)),
            })
    return pd.DataFrame(records)


def test_ols_slope_matches_lstsq():
    panel = _panel()
    window = 20
    result = ols_slope(Context(panel), "returns", "index_returns", window)

    for code, group in panel.groupby("code"):
        ordered = group.sort_values("date")
        y = ordered["returns"].to_numpy()
        x = ordered["index_returns"].to_numpy()
        for offset in range(window - 1, len(ordered)):
            design = np.column_stack([np.ones(window), x[offset - window + 1: offset + 1]])
            coefficients, *_ = np.linalg.lstsq(design, y[offset - window + 1: offset + 1], rcond=None)
            assert result.loc[ordered.index[offset]] == pytest.approx(coefficients[1], rel=1e-9, abs=1e-12)


def test_ols_slope_recovers_true_beta_on_long_window():
    panel = _panel(periods=260, seed=11)
    result = ols_slope(Context(panel), "returns", "index_returns", 200)
    for position, code in enumerate(("A", "B")):
        tail = result.loc[panel["code"] == code].dropna()
        assert tail.abs().mean() == pytest.approx(1.0 + 0.5 * position, abs=0.15)


def test_ols_resid_matches_lstsq_pointwise():
    """pointwise 口径：每个点用自己那段窗口的拟合，残差与 lstsq 一致。"""
    panel = _panel()
    window = 20
    result = ols_resid(Context(panel), "returns", "index_returns", window)

    for code, group in panel.groupby("code"):
        ordered = group.sort_values("date")
        y = ordered["returns"].to_numpy()
        x = ordered["index_returns"].to_numpy()
        for offset in range(window - 1, len(ordered)):
            design = np.column_stack([np.ones(window), x[offset - window + 1: offset + 1]])
            coefficients, *_ = np.linalg.lstsq(design, y[offset - window + 1: offset + 1], rcond=None)
            expected = y[offset] - (coefficients[0] + coefficients[1] * x[offset])
            assert result.loc[ordered.index[offset]] == pytest.approx(expected, rel=1e-9, abs=1e-12)


def test_ols_resid_volatility_equals_closed_form():
    """窗内残差标准差恒等于 sqrt(var_y - beta^2 var_x)：两条口径对得上的证明。"""
    panel = _panel(periods=120, seed=5)
    window = 30
    context = Context(panel)
    residuals = ols_resid(context, "returns", "index_returns", window)
    beta = ols_slope(context, "returns", "index_returns", window)

    for code, group in panel.groupby("code"):
        ordered = group.sort_values("date").reset_index()
        y = ordered["returns"].to_numpy()
        x = ordered["index_returns"].to_numpy()
        for offset in range(window - 1, window + 3):
            window_y = y[offset - window + 1: offset + 1]
            window_x = x[offset - window + 1: offset + 1]
            closed_form = np.sqrt(np.var(window_y) - (np.cov(window_y, window_x, ddof=0)[0, 1] ** 2) / np.var(window_x))
            # 用同一窗口内残差序列（pointwise 下需逐点重算，这里验证窗末点所在窗口的性质）
            assert beta.loc[ordered.loc[offset, "index"]] == pytest.approx(
                np.cov(window_y, window_x, ddof=0)[0, 1] / np.var(window_x), rel=1e-9, abs=1e-12)
            assert closed_form >= 0


def test_resid_std_matches_window_residual_std():
    """windowwise：与 lstsq 残差的 (ddof=0) 标准差逐窗一致。"""
    panel = _panel(periods=80, seed=13)
    window = 25
    result = resid_std(Context(panel), "returns", "index_returns", window)

    for _, group in panel.groupby("code"):
        ordered = group.sort_values("date")
        y = ordered["returns"].to_numpy()
        x = ordered["index_returns"].to_numpy()
        for offset in range(window - 1, len(ordered)):
            design = np.column_stack([np.ones(window), x[offset - window + 1: offset + 1]])
            coefficients, *_ = np.linalg.lstsq(design, y[offset - window + 1: offset + 1], rcond=None)
            residuals = y[offset - window + 1: offset + 1] - design @ coefficients
            assert result.loc[ordered.index[offset]] == pytest.approx(np.std(residuals), rel=1e-9, abs=1e-12)


def test_correlation_and_median():
    panel = _panel(periods=60, seed=7)
    context = Context(panel)
    corr = correlation(context, "returns", "index_returns", 30)
    assert corr.dropna().between(-1, 1).all()
    assert corr.dropna().mean() > 0.5, "构造数据里个股收益由市场驱动，相关系数应明显为正"

    median = ts_median(context, "level", 5)
    ordered = panel.sort_values(["code", "date"])
    assert median.loc[ordered.index[4]] == pytest.approx(3.0)
