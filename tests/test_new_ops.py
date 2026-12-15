"""avg / ts_rank / ts_count / sign / winsorize 的验收测试。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_ops.cross_ops import winsorize
from factor_ops.math_ops import sign
from factor_ops.panel import Context
from factor_ops.stats_ops import ts_count
from factor_ops.time_ops import avg, ts_rank


def _panel(values, code="A"):
    return pd.DataFrame({
        "date": pd.bdate_range("2024-01-01", periods=len(values)),
        "code": code,
        "x": values,
    })


def test_avg_is_period_average_of_endpoints():
    context = Context(_panel([10.0, 20.0, 30.0, 40.0]))
    result = avg(context, "x", 2)
    assert np.isnan(result.iloc[0])
    np.testing.assert_allclose(result.iloc[1:].to_numpy(), [15.0, 25.0, 35.0])


def test_ts_rank_is_time_series_percentile():
    context = Context(_panel([1.0, 2.0, 3.0, 4.0]))
    result = ts_rank(context, "x", 4)
    assert result.iloc[:3].isna().all()
    assert result.iloc[3] == pytest.approx(1.0)


def test_ts_count_counts_non_missing_in_window():
    context = Context(_panel([1.0, np.nan, 3.0, 4.0]))
    result = ts_count(context, "x", 3)
    assert result.iloc[2] == pytest.approx(2.0)
    assert result.iloc[3] == pytest.approx(2.0)


def test_sign():
    context = Context(_panel([-2.0, 0.0, 3.0, np.nan]))
    np.testing.assert_allclose(sign(context, "x").to_numpy(), [-1.0, 0.0, 1.0, np.nan], equal_nan=True)


def test_winsorize_clips_cross_section():
    panel = pd.DataFrame({
        "date": pd.to_datetime(["2024-01-02"] * 5),
        "code": list("ABCDE"),
        "x": [1.0, 2.0, 3.0, 4.0, 100.0],
    })
    result = winsorize(Context(panel), "x", 0.1, 0.9)
    assert result.iloc[4] < 100.0, "极值应被截断"
    assert result.iloc[2] == pytest.approx(3.0), "中间值不变"
