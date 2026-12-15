"""截面算子：rank / zscore 的验收测试。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_ops.cross_ops import rank, zscore
from factor_ops.panel import Context


def _panel():
    dates = pd.to_datetime(["2024-01-02", "2024-01-03"])
    records = []
    for date in dates:
        for code, value in (("A", 1.0), ("B", 2.0), ("C", 4.0), ("D", 5.0)):
            records.append({"date": date, "code": code, "x": value})
    return pd.DataFrame(records)


def test_rank_is_cross_sectional_not_time_series():
    panel = _panel()
    result = rank(Context(panel), "x")
    for _, group in panel.groupby("date"):
        ranks = result.loc[group.index].to_numpy()
        np.testing.assert_allclose(ranks, [0.25, 0.5, 0.75, 1.0])


def test_zscore_hand_computed():
    panel = _panel()
    result = zscore(Context(panel), "x")
    values = np.array([1.0, 2.0, 4.0, 5.0])
    expected = (values - values.mean()) / values.std(ddof=0)
    np.testing.assert_allclose(result.iloc[:4].to_numpy(), expected, rtol=1e-12)


def test_single_stock_cross_section_is_degenerate():
    """截面只有一只股票：zscore 应缺失（标准差为 0），rank 恒为 1。"""
    panel = pd.DataFrame({"date": pd.to_datetime(["2024-01-02"]), "code": "A", "x": 3.0})
    context = Context(panel)
    assert np.isnan(zscore(context, "x").iloc[0])
    assert rank(context, "x").iloc[0] == pytest.approx(1.0)


def test_missing_values_are_not_ranked():
    panel = _panel()
    panel.loc[panel["code"] == "B", "x"] = np.nan
    result = rank(Context(panel), "x")
    assert result[panel["code"] == "B"].isna().all()
