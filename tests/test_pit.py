"""财务字段按公告日对齐：公告前必须缺失，绝不能出现前视偏差。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_ops.data import attach_pit_financials
from factor_ops.expr import evaluate
from factor_ops.panel import Context, ContractError


def _panel():
    dates = pd.to_datetime(["2023-04-20", "2023-04-27", "2023-04-28", "2023-05-04"])
    return pd.DataFrame({"date": dates, "code": "A", "close": [10.0, 10.5, 11.0, 11.5]})


FINANCIALS = pd.DataFrame({
    "code": ["A", "A"],
    "report_period": ["2022-12-31", "2023-03-31"],
    "ann_date": ["2023-03-30", "2023-04-28"],
    "np_ttm": [100.0, 120.0],
})


def test_value_switches_on_announcement_date_not_report_period():
    context = attach_pit_financials(Context(_panel()), FINANCIALS, ["np_ttm"])
    values = context.series("np_ttm")
    assert values.iloc[0] == pytest.approx(100.0)   # 年报已公告
    assert values.iloc[1] == pytest.approx(100.0)   # 一季报公告前一天：仍是旧值
    assert values.iloc[2] == pytest.approx(120.0)   # 公告当日生效
    assert values.iloc[3] == pytest.approx(120.0)


def test_before_first_announcement_is_missing():
    panel = _panel()
    panel["date"] = pd.to_datetime(["2023-03-20", "2023-03-29", "2023-04-28", "2023-05-04"])
    context = attach_pit_financials(Context(panel), FINANCIALS, ["np_ttm"])
    assert context.series("np_ttm").iloc[:2].isna().all()


def test_expression_can_use_financial_field():
    context = attach_pit_financials(Context(_panel()), FINANCIALS, ["np_ttm"])
    pe_inverse = evaluate("np_ttm / close", context)
    assert pe_inverse.notna().sum() == 4
    assert pe_inverse.iloc[0] == pytest.approx(10.0)


def test_missing_announcement_date_is_rejected():
    broken = FINANCIALS.drop(columns=["ann_date"])
    with pytest.raises(ContractError):
        attach_pit_financials(Context(_panel()), broken, ["np_ttm"])
