"""codegen：生成的 compute(panel) 必须与 evaluate 逐点一致。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_ops.codegen import RUNTIME, generate, to_python
from factor_ops.expr import ExprError, evaluate
from factor_ops.panel import Context

CASES = [
    "ts_std(returns, 20) * sqrt(252)",
    "delay(close, 21) / delay(close, 252) - 1",
    "ts_mean(turn, 20) / ts_mean(turn, 252) - 1",
    "ts_mean((close - low) / max(high - low, 1e-8), 20)",
    "ols_slope(returns, index_returns, 60)",
    "resid_std(returns, index_returns, 20) * sqrt(252)",
    "rank(delay(close, 1) / close - 1)",
]


def _panel(periods=80, codes=("A", "B")):
    rng = np.random.default_rng(5)
    dates = pd.bdate_range("2022-01-03", periods=periods)
    records = []
    for position, code in enumerate(codes):
        close = 10.0 + 4.0 * position
        for date in dates:
            previous = close
            close = max(previous * (1.0 + rng.normal(0.0004, 0.02)), 1.0)
            records.append({
                "date": date, "code": code, "close": close,
                "open": previous * (1.0 + rng.normal(0, 0.006)),
                "high": max(previous, close) * (1.0 + abs(rng.normal(0, 0.01))),
                "low": min(previous, close) * (1.0 - abs(rng.normal(0, 0.01))),
                "volume": 1_000_000.0, "amount": 1.0e7,
                "turn": 0.01 + 0.0005 * position,
                "index_returns": float(rng.normal(0.0003, 0.01)),
            })
    frame = pd.DataFrame(records)
    ordered = frame.sort_values(["code", "date"])
    frame["returns"] = ordered.groupby("code")["close"].pct_change().reindex(frame.index)
    return frame


def _load(expression: str):
    source = RUNTIME + "\n\n" + to_python(expression) + "\n"
    namespace: dict = {}
    exec(compile(source, "<generated>", "exec"), namespace)
    return namespace["compute"]


@pytest.mark.parametrize("expression", CASES)
def test_generated_matches_evaluate(expression):
    panel = _panel()
    computed = _load(expression)(panel)
    expected = evaluate(expression, Context(panel))
    np.testing.assert_array_equal(computed.isna().to_numpy(), expected.isna().to_numpy())
    np.testing.assert_allclose(computed.to_numpy(), expected.to_numpy(), rtol=1e-10, atol=1e-12)


def test_generated_source_is_self_contained():
    source = RUNTIME + "\n\n" + to_python("ts_std(returns, 20)")
    assert "import numpy" in source and "import pandas" in source
    assert "factor_ops" not in source, "生成物不能反过来依赖本库"


def test_unknown_operator_is_rejected():
    with pytest.raises(ExprError):
        generate("ts_median_x(close, 5)")


def test_derived_fields_are_prepared():
    """面板只有 OHLCV 时，returns / turn / amount 由 _prepare 派生或别名。"""
    panel = _panel().drop(columns=["turn", "amount"])
    panel = panel.assign(total_turnover=1.0e7, turnover_rate=0.02)
    computed = _load("ts_mean(turn, 20)")(panel)
    assert computed.notna().any()
