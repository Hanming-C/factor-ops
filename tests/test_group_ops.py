"""分组算子：行业均值 / 中位数 / 组内排名 / 中性化（含表达式路径）。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_ops.expr import evaluate
from factor_ops.group_ops import group_rank, industry_mean, industry_median, neutralize
from factor_ops.panel import Context


def _panel():
    """用登记过的字段名 high 承载数值；分组字段用 industry。"""
    date = pd.to_datetime(["2024-01-02"] * 4 + ["2024-01-03"] * 4)
    return pd.DataFrame({
        "date": date,
        "code": ["A", "B", "C", "D"] * 2,
        "high": [1.0, 3.0, 10.0, 20.0, 2.0, 4.0, 10.0, 30.0],
        "industry": ["bank", "bank", "tech", "tech"] * 2,
    })


def test_industry_mean_is_per_day_per_industry():
    context = Context(_panel())
    result = industry_mean(context, "high", "industry")
    np.testing.assert_allclose(result.iloc[:4].to_numpy(), [2.0, 2.0, 15.0, 15.0])
    np.testing.assert_allclose(result.iloc[4:].to_numpy(), [3.0, 3.0, 20.0, 20.0])


def test_industry_median_and_neutralize():
    context = Context(_panel())
    median = industry_median(context, "high", "industry")
    np.testing.assert_allclose(median.iloc[:4].to_numpy(), [2.0, 2.0, 15.0, 15.0])
    neutral = neutralize(context, "high", "industry")
    np.testing.assert_allclose(neutral.iloc[:4].to_numpy(), [-1.0, 1.0, -5.0, 5.0])


def test_group_rank_within_industry():
    context = Context(_panel())
    result = group_rank(context, "high", "industry")
    np.testing.assert_allclose(result.iloc[:4].to_numpy(), [0.5, 1.0, 0.5, 1.0])


def test_missing_group_stays_missing():
    panel = _panel()
    panel.loc[0, "industry"] = np.nan
    context = Context(panel)
    assert np.isnan(industry_mean(context, "high", "industry").iloc[0])
    assert np.isnan(neutralize(context, "high", "industry").iloc[0])


def test_expression_can_group_by_industry():
    """表达式里 industry 作为分组键传入，不能被强转数值。"""
    result = evaluate("neutralize(high, industry)", Context(_panel()))
    np.testing.assert_allclose(result.iloc[:4].to_numpy(), [-1.0, 1.0, -5.0, 5.0])


def test_looks_up_field_attached_later():
    """行业可以先挂进 Context 再被算子使用。"""
    panel = _panel().drop(columns=["industry"])
    context = Context(panel).with_field("industry", pd.Series(["bank", "bank", "tech", "tech"] * 2))
    np.testing.assert_allclose(industry_mean(context, "high", "industry").iloc[:4].to_numpy(), [2.0, 2.0, 15.0, 15.0])
