"""表达式语言的解析、求值与错误码。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_ops.expr import ALIASES, FUNCTIONS, ExprError, analyze, canonical, clean, evaluate
from factor_ops.panel import Context


def _panel(periods=40):
    dates = pd.bdate_range("2024-01-01", periods=periods)
    records = []
    for code, base in (("A", 10.0), ("B", 20.0)):
        close = base
        for position, date in enumerate(dates):
            close = close * (1.0 + 0.01 * (position % 3 - 1))
            records.append({
                "date": date, "code": code, "close": close,
                "open": close * 0.995, "high": close * 1.01, "low": close * 0.99,
                "volume": 1_000_000.0, "amount": 1e7 + position, "turn": 0.01 + 0.001 * position,
            })
    return pd.DataFrame(records)


def test_analyze_splits_functions_and_fields():
    info = analyze("ts_mean((high - low) / delay(close, 1), 20)")
    assert info.functions == ["delay", "ts_mean"]
    assert info.fields == ["close", "high", "low"]
    assert info.numbers == [1, 20]
    assert info.unknown_functions == []
    assert info.error is None


def test_function_names_are_not_counted_as_fields():
    """回归：函数名（delay、ts_mean）不得进入 fields/unknown_fields。"""
    info = analyze("ts_std(returns, 20) * sqrt(252)")
    assert info.fields == ["returns"]
    assert info.unknown_fields == []
    assert info.functions == ["sqrt", "ts_std"]


def test_regression_expressions_run():
    """回归类算子接入表达式引擎：窗口在第 3 个参数，不能被误判成未绑定。"""
    from factor_ops.expr import window_argument
    assert window_argument("ols_slope") == 2
    assert window_argument("ts_mean") == 1
    assert window_argument("abs") == -1

    panel = _panel(periods=60)
    context = Context(panel)
    returns = panel.sort_values(["code", "date"]).groupby("code")["close"].pct_change()
    context = context.with_field("returns", returns.reindex(panel.index))
    context = context.with_field("index_returns", returns.reindex(panel.index).fillna(0.0))
    beta = evaluate("ols_slope(returns, index_returns, 20)", context)
    ivol = evaluate("stddev(ols_resid(returns, index_returns, 20), 20) * sqrt(252)", context)
    assert beta.notna().any() and ivol.notna().any()
    assert ivol.dropna().ge(0).all()


def test_comment_is_ignored():
    assert clean("delay(close, 21) / delay(close, 252) - 1  # 注释 ts_sum(x, 3)") == \
        "delay(close, 21) / delay(close, 252) - 1"
    info = analyze("delay(close, 5)  # 这段注释里有 ts_max(x, 3)")
    assert info.functions == ["delay"]


def test_evaluate_matches_manual_computation():
    panel = _panel()
    context = Context(panel)
    expression = "ts_mean((high - low) / delay(close, 1), 20)"
    result = evaluate(expression, context)

    ordered = panel.sort_values(["code", "date"])
    for code, group in ordered.groupby("code"):
        close = group["close"].to_numpy()
        amplitude = (group["high"].to_numpy() - group["low"].to_numpy()) / np.roll(close, 1)
        amplitude[0] = np.nan
        expected = pd.Series(amplitude).rolling(20).mean().to_numpy()
        positions = group.index[result.loc[group.index].notna()]
        np.testing.assert_allclose(
            result.loc[positions].to_numpy(),
            expected[[list(group.index).index(i) for i in positions]],
            rtol=1e-10, atol=1e-12,
        )


def test_error_codes():
    context = Context(_panel())
    with pytest.raises(ExprError) as error:
        evaluate("ts_rankp(close, 20)", context)
    assert error.value.code == "E_UNKNOWN_OP"

    with pytest.raises(ExprError) as error:
        evaluate("close + earnings", context)
    assert error.value.code == "E_UNKNOWN_FIELD"

    with pytest.raises(ExprError) as error:
        evaluate("ts_mean(close, 0)", context)
    assert error.value.code == "E_BAD_PARAM"

    with pytest.raises(ExprError) as error:
        evaluate("close ** 2", context)
    assert error.value.code == "E_SYNTAX"

    with pytest.raises(ExprError) as error:
        evaluate("log(float_shares * close)", context)
    assert error.value.code == "E_MISSING_FIELD"


def test_alias_table_points_to_registered_operators():
    """别名只做映射，必须指向已注册的规范算子；别名出现在表达式里不得被当成未知算子。"""
    for alias, target in ALIASES.items():
        assert target in FUNCTIONS, f"别名 {alias} 指向未注册算子 {target}"
        assert alias in FUNCTIONS, f"别名 {alias} 没有可用实现"
        assert FUNCTIONS[alias] is FUNCTIONS[target], "别名必须与规范算子同一实现"
    info = analyze("count(dividend, 20) / 3")
    assert info.unknown_functions == [] and "dividend" in info.fields
    assert canonical("count") == "ts_count" and canonical("ts_mean") == "ts_mean"
