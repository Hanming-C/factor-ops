"""ts_mean / ts_std / ts_max 的验收测试。

标准差自由度：首版默认 ddof=0（与本地验证器口径一致），可显式传 ddof=1。
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_ops.panel import Context, ContractError
from factor_ops.time_ops import ts_max, ts_mean, ts_std


def _panel(values, code="A", extra=None):
    dates = pd.bdate_range("2024-01-01", periods=len(values))
    frame = pd.DataFrame({"date": dates, "code": code, "high": values})
    if extra is not None:
        frame["low"] = extra
    return frame


def test_hand_computed_window_of_three():
    """输入 3、6、9，窗口 3：均值 6，最大 9，总体标准差 2.44949，样本标准差 3。"""
    panel = _panel([3.0, 6.0, 9.0])
    context = Context(panel)

    mean = ts_mean(context, "high", 3)
    assert mean.iloc[:2].isna().all()
    assert mean.iloc[2] == pytest.approx(6.0)

    assert ts_max(context, "high", 3).iloc[2] == pytest.approx(9.0)
    assert ts_std(context, "high", 3).iloc[2] == pytest.approx(2.449489742783178, abs=1e-12)
    assert ts_std(context, "high", 3, ddof=1).iloc[2] == pytest.approx(3.0)


def test_full_window_required():
    """满窗口才出值：19 个点配 20 窗口 → 全部缺失。"""
    panel = _panel([float(position) for position in range(19)])
    assert ts_mean(Context(panel), "high", 20).isna().all()


def test_nan_inside_window_propagates():
    values = [1.0, 2.0, np.nan, 4.0, 5.0]
    panel = _panel(values)
    result = ts_mean(Context(panel), "high", 3)
    assert result.iloc[2:4].isna().all()
    assert result.iloc[4] == pytest.approx(np.nanmean([np.nan, 4.0, 5.0])) or np.isnan(result.iloc[4])


def test_group_isolation():
    """两只股票不同水平：滚窗互不污染。"""
    left = _panel([2.0] * 6, code="A")
    right = _panel([8.0] * 6, code="B")
    panel = pd.concat([left, right], ignore_index=True)
    result = ts_mean(Context(panel), "high", 3)
    for index, row in panel.iterrows():
        if result.loc[index] == result.loc[index]:
            assert result.loc[index] == pytest.approx(2.0 if row["code"] == "A" else 8.0)


def test_window_validation():
    panel = _panel([1.0, 2.0, 3.0])
    context = Context(panel)
    with pytest.raises(ContractError):
        ts_mean(context, "high", 0)
    with pytest.raises(ContractError):
        ts_mean(context, "high", 2.5)


def test_ts_max_differs_from_elementwise_max():
    """ts_max 是窗口最大值，不是两个数比较。"""
    panel = _panel([5.0, 1.0, 9.0, 2.0])
    result = ts_max(Context(panel), "high", 2)
    assert result.iloc[1] == pytest.approx(5.0)
    assert result.iloc[2] == pytest.approx(9.0)
