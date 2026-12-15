"""逐元素算子的边界测试。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_ops.math_ops import absolute, log, maximum, sqrt
from factor_ops.panel import Context


def _context(values):
    panel = pd.DataFrame({
        "date": pd.bdate_range("2024-01-01", periods=len(values)),
        "code": "A",
        "x": values,
    })
    return Context(panel), panel


def test_absolute_and_sqrt_domain():
    context, panel = _context([-4.0, 0.0, 9.0])
    np.testing.assert_allclose(absolute(context, "x").to_numpy(), [4.0, 0.0, 9.0])
    result = sqrt(context, "x")
    assert np.isnan(result.iloc[0]), "负数开方必须返回缺失"
    np.testing.assert_allclose(result.iloc[1:].to_numpy(), [0.0, 3.0])


def test_log_domain():
    context, _ = _context([0.0, -1.0, np.e])
    result = log(context, "x")
    assert np.isnan(result.iloc[0]) and np.isnan(result.iloc[1])
    assert result.iloc[2] == pytest.approx(1.0)


def test_maximum_is_elementwise_and_keeps_nan():
    context, _ = _context([1.0, np.nan, 3.0])
    result = maximum(context, "x", 2.0)
    np.testing.assert_allclose(result.to_numpy(), [2.0, np.nan, 3.0], equal_nan=True)
