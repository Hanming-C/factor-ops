"""公式列转写：字段记号、平台指标、三元与逻辑写法，以及「别把规范名改坏」。"""
from __future__ import annotations

import pytest

from factor_ops.library_input import to_canonical
from factor_ops.lowering import lower
from factor_ops.target_agentmatrix import compile_record


def canonical(text):
    return to_canonical(text)[0]


def record(**columns):
    return dict({"factor_id": "HM:CHECK"}, **columns)


def test_canonical_names_are_never_rewritten_to_aliases():
    """别名表里有 Rank / Slope / Resi 这些大写写法，转写不能把规范名反过来改大写：
    下游 lowering 按规范名匹配特殊写法，一旦变成 Rank 就会整片失效。"""
    assert canonical("rank(close)") == "rank(close)"
    assert canonical("max(close, 1)") == "max(close, 1)"
    assert canonical("abs(close)") == "abs(close)"
    assert canonical("stddev(close, 5)") == "stddev(close, 5)"
    assert canonical("Rank(close)") == "rank(close)"
    # 别名只做拼写归一，指向哪个规范算子由引擎的别名表决定
    assert canonical("Slope(close, 20)") == "slope(close, 20)"
    assert canonical("Resi(close, 20)") == "resi(close, 20)"


def test_uppercase_fields_and_adv():
    assert canonical("correlation(CLOSE, VOLUME, 6)") == "correlation(close, volume, 6)"
    assert canonical("correlation(CLOSE, ADV20, 6)") == "correlation(close, ts_mean(amount, 20), 6)"
    assert canonical("IndNeutralize(VWAP, IndClass.industry)") == "neutralize(vwap, industry)"
    # 没登记的细分行业不猜：原样留着，让字段契约报「未登记字段」
    assert "sector" in canonical("IndNeutralize(close, IndClass.sector)")


def values(text):
    """把 (可能是平台写法的) 表达式跑在一条小面板上，返回结果列表。"""
    import pandas as pd

    from factor_ops.expr import evaluate
    from factor_ops.panel import Context

    data = pd.DataFrame({
        "date": pd.bdate_range("2022-01-03", periods=3),
        "code": "A",
        "close": [3.0, 1.0, 2.0],
        "open": [1.0, 2.0, 2.0],
    })
    return list(evaluate(canonical(text), Context(data)))


def test_ternary_and_logical_translation():
    # 括号保留与否不影响结果，所以比数值而不是比字符串
    assert values("(close > open) ? 1 : -1") == [1.0, -1.0, -1.0]
    assert values("((close > open) || (close > 0)) ? 1 : 0") == [1.0, 1.0, 1.0]
    assert values("(close > open) && (close > 0)") == [min(1.0, 1.0), min(0.0, 1.0), min(0.0, 1.0)]
    # 嵌套三元由内向外逐层展开
    # 第 3 行 close=open 为假、close>0 为真 → 取内层真分支 2
    assert values("(close > open) ? 1 : ((close > 0) ? 2 : 3)") == [1.0, 2.0, 2.0]
    assert "if_else" in canonical("(close > open) ? 1 : -1")
    assert "max" in canonical("(close > open) || (close > 0)")


def test_bare_math_symbols_get_parentheses():
    """「×√252」「ln MktCap」这类不带括号的写法要补成函数调用。"""
    assert canonical("Std($returns, 20) × √252") == "ts_std(returns, 20) * sqrt(252)"
    assert canonical("ln(market_cap)") == "log(cap)"
    assert canonical("ln market_cap") == "log(cap)"
    assert canonical("log_return") == "log_return"      # 字段名不能被切开


def test_full_width_punctuation_and_symbols():
    assert canonical("close×volume") == "close*volume"
    assert canonical("（close＋open）÷2") == "(close+open)/2"
    # 中文顿号当逗号、全角等号当等号
    assert canonical("max(close、open)") == "max(close,open)"


def test_indicator_expansion_still_works_after_the_new_layers():
    assert canonical("ATR($close, $high, $low, 10)").startswith("(ts_mean(max(max(high - low")
    assert canonical("RSI($close, 6)").startswith("(sma(max(close - delay(close, 1), 0), 6, 1)")


def test_lowering_special_cases_survive_translation():
    """count(dividend, 3y) 与加权和这类只有 lowering 认得的写法，必须先被它吃掉。"""
    text, _ = lower(record(calc_expr="count(dividend, 3y) / 3"))
    assert "dividend_events_y0" in text and "count(" not in text
    text, _ = lower(record(calc_expr="sum(k=1..3, w_k * f_k)"))
    assert text == "w_1 * f_1 + w_2 * f_2 + w_3 * f_3"


def test_compiler_accepts_platform_notation_end_to_end():
    for expression in (
        "correlation(CLOSE, ADV20, 6)",
        "(((sum(high, 20) / 20) < high) ? (-1 * delta(high, 2)) : 0)",
        "Slope($close, 20)/$close",
        "Rsquare($close, 20)",
        "Resi($close, 20)/$close",
    ):
        result = compile_record(record(formula_expr=expression))
        assert result.status.startswith("COMPILED"), (expression, result.status, result.reason)
    # 三元写法能转写出来即可；这条算出来近似常数，卡在测试参考值那一步属于另一类问题
    ternary = compile_record(record(
        formula_expr="((0.5 < rank((sum(correlation(rank(volume), rank(vwap), 6), 2) / 2.0))) ? (-1 * 1) : 1)"))
    assert "if_else" in (ternary.expression or "")
    assert ternary.status in {"COMPILED", "COMPILED_DEMO_BLOCKED", "BLOCKED_DATA"}


def test_unregistered_names_still_reported():
    result = compile_record(record(formula_expr="correlation(CLOSE, sector_flow, 6)"))
    assert not result.status.startswith("COMPILED")
    assert "sector_flow" in (result.reason or "")


def test_translation_never_silently_changes_meaning():
    """这四条都是「译完还能跑、但意思变了」的真实案例，必须逐条锁住。"""
    # ① 三元条件不带括号：比较式整段都要进 if_else，不能只剩最后一个词
    assert canonical("close > open ? high - low : 0") == "if_else(close > open,high - low,0)"
    # ② 嵌套三元是右结合：x ? y : z ? p : q  ==  x ? y : (z ? p : q)
    assert canonical("x ? y : z ? p : q") == "if_else(x,y,if_else(z,p,q))"
    # ③ 百分号按小数口径折算：5% 是 0.05；「× 100%」正好落在小数口径上
    assert canonical("close * 5%") == "close * (5/100)"
    assert canonical("换手率 = 成交量 / 流通股本 × 100%") == "volume / float_shares * (100/100)"
    # ④ 剥「因子名 = 」前缀不能吃掉比较运算
    assert canonical("close == open") == "close == open"
    assert canonical("a != b") == "a != b"


def test_ternary_values_after_the_fix():
    """数值上也要对：三条表达式在面板上算出来的必须等于手算结果。"""
    import pandas as pd

    from factor_ops.expr import evaluate
    from factor_ops.panel import Context

    data = pd.DataFrame({"date": pd.bdate_range("2024-01-01", periods=3), "code": "A",
                         "close": [3.0, 1.0, 2.0], "open": [1.0, 2.0, 2.0],
                         "high": [5.0, 5.0, 5.0], "low": [0.0, 0.0, 0.0], "returns": [0.0, 0.0, 0.0]})
    # close > open 时取 high - low，否则 0
    # high - low = 5 - 0 = 5；只有第一行 close(3) > open(1) 成立
    assert list(evaluate(canonical("close > open ? high - low : 0"), Context(data))) == [5.0, 0.0, 0.0]


def test_translation_reports_every_change_it_made():
    """审计靠翻译器自己申报：每一步改了哪个数字、加了哪个算子，必须可追溯。"""
    from factor_ops.library_input import translate

    result = translate("Mean($close, 24M) * 5% > 0 ? high - low : 0")
    assert result.text == "if_else(ts_mean(close,504) * (5/100) > 0,high - low,0)"
    steps = {step["rule"]: step for step in result.steps}
    assert steps["period"]["numbers"] == ["24"] and steps["period"]["numbers_added"] == ["504"]
    assert steps["percent"]["numbers_added"] == ["100"]
    assert steps["ternary"]["calls_added"] == ["if_else"]
    assert steps["alias"]["calls_added"] == ["ts_mean"] and steps["alias"]["calls_removed"] == ["Mean"]
    # 没有任何一步是「占位」的：所有步骤名都在标签表里
    from factor_ops.library_input import STEP_LABELS
    assert all(step["rule"] in STEP_LABELS for step in result.steps)
