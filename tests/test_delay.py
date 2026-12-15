"""delay 的验收测试（T1/T3/T4/T5/T6）。

样本就是设计文档第 6 页那张表，先写期望值再写实现。
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_ops.panel import Context, ContractError
from factor_ops.time_ops import delay


def _panel(rows):
    return pd.DataFrame(rows, columns=["date", "code", "close"])


DATES = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"])


def test_matches_hand_computed_table():
    """A 在 D2 停牌（缺失）：D3 取到的是 D2 的缺失，不能跳到 D1。"""
    panel = _panel([
        (DATES[0], "A", 10.0), (DATES[1], "A", np.nan), (DATES[2], "A", 12.0), (DATES[3], "A", 13.0),
        (DATES[0], "B", 100.0), (DATES[1], "B", 101.0), (DATES[2], "B", 102.0), (DATES[3], "B", 103.0),
    ])
    result = delay(Context(panel), "close", 1)

    expected = {
        (DATES[0], "A"): np.nan, (DATES[1], "A"): 10.0, (DATES[2], "A"): np.nan, (DATES[3], "A"): 12.0,
        (DATES[0], "B"): np.nan, (DATES[1], "B"): 100.0, (DATES[2], "B"): 101.0, (DATES[3], "B"): 102.0,
    }
    for index, row in panel.iterrows():
        want = expected[(row["date"], row["code"])]
        if np.isnan(want):
            assert np.isnan(result.loc[index]), (row["date"], row["code"])
        else:
            assert result.loc[index] == want, (row["date"], row["code"])


def test_first_row_of_each_stock_is_missing():
    """T3：B 的第一行不能接上 A 的最后一个值。"""
    panel = _panel([(date, code, 10.0 + position) for code in ("A", "B") for position, date in enumerate(DATES)])
    result = delay(Context(panel), "close", 1)
    for code in ("A", "B"):
        first = panel[(panel["code"] == code)].index[0]
        assert np.isnan(result.loc[first])


def test_zero_lag_returns_input_and_negative_rejected():
    panel = _panel([(date, "A", float(position + 1)) for position, date in enumerate(DATES)])
    context = Context(panel)
    np.testing.assert_allclose(delay(context, "close", 0).to_numpy(), panel["close"].to_numpy())
    with pytest.raises(ContractError):
        delay(context, "close", -1)


def test_output_follows_shuffled_input_order():
    """T4：输入乱序 + 自定义索引，输出按索引对齐而不是按位置。"""
    panel = _panel([(date, "A", float(position + 1)) for position, date in enumerate(DATES)])
    panel.index = ["row-3", "row-2", "row-1", "row-0"]
    straight = delay(Context(panel), "close", 1)
    shuffled = panel.sample(frac=1.0, random_state=7)
    mixed = delay(Context(shuffled), "close", 1)
    assert list(mixed.index) == list(shuffled.index)
    np.testing.assert_allclose(
        mixed.sort_index().to_numpy(), straight.sort_index().to_numpy(), equal_nan=True
    )


def test_short_history_and_empty_panel():
    """T6：不足步长全缺失；空面板不崩。"""
    short = _panel([(DATES[0], "A", 10.0), (DATES[1], "A", 11.0)])
    assert delay(Context(short), "close", 5).isna().all()
    empty = short.iloc[0:0]
    assert len(delay(Context(empty), "close", 1)) == 0


def test_missing_field_and_duplicate_key():
    panel = _panel([(DATES[0], "A", 10.0)])
    with pytest.raises(ContractError):
        delay(Context(panel), "turn", 1)
    duplicated = pd.concat([panel, panel], ignore_index=True)
    with pytest.raises(ContractError):
        Context(duplicated)
