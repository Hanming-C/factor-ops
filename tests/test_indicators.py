"""技术指标展开：能展开、算得出，且关键几个指标与手算逐位一致。"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ashare_ops import compute  # noqa: E402

from ashare_ops import indicators  # noqa: E402

sys.path.insert(0, str(ROOT / "tools"))
from indicator_expand import expand, panel  # noqa: E402


def bars(close, high=None, low=None, open_=None, volume=None, code="A"):
    close = np.asarray(close, dtype="float64")
    count = len(close)
    high = close if high is None else np.asarray(high, dtype="float64")
    low = close if low is None else np.asarray(low, dtype="float64")
    open_ = close if open_ is None else np.asarray(open_, dtype="float64")
    volume = np.ones(count) if volume is None else np.asarray(volume, dtype="float64")
    return pd.DataFrame({
        "date": pd.bdate_range("2023-01-02", periods=count),
        "code": code, "open": open_, "high": high, "low": low, "close": close,
        "volume": volume, "vwap": (high + low + close) / 3,
        "returns": np.concatenate([[0.0], np.diff(close) / close[:-1]]),
    })


def last(series):
    return float(series.iloc[-1])


def expr(name, **params):
    """取指标展开后的表达式；指标名本身不是算子，必须走展开这一层。"""
    return indicators.render(name, params)


def test_every_indicator_expands_and_runs():
    report = expand()
    broken = [row for row in report["indicators"] if row["status"] not in ("ok", "needs_confirm")]
    assert not broken, broken
    for row in report["indicators"]:
        if row["status"] == "needs_confirm":
            continue
        assert "{" not in row["expression"] and "}" not in row["expression"], row
        assert row["valid"] > 0, row
    # 口径待确认的条目必须有明确标记，且不许混进「已铺开」
    assert report["counts"].get("needs_confirm", 0) == sum(
        1 for row in report["indicators"] if row["needs_confirm"])
    assert report["counts"]["ok"] == len(report["indicators"]) - report["counts"].get("needs_confirm", 0)
    # 中间量代换不能有残留：{参数} 与 where 名都要被消掉
    for row in report["indicators"]:
        if row["status"] == "needs_confirm":
            continue
        assert "{" not in row["expression"] and "}" not in row["expression"], row
        assert row["valid"] > 0, row


def test_rendered_expressions_are_registered_operators():
    from ashare_ops import analyze

    for name in indicators.names():
        info = analyze(indicators.render(name))
        assert not info.error, (name, info.error)
        assert not info.unknown_functions, (name, info.unknown_functions)
        assert not info.unknown_fields, (name, info.unknown_fields)


def test_ts_mad_matches_hand_computation():
    data = bars([1.0, 2.0, 3.0, 4.0])
    # 均值 2.5 → 平均绝对离差 = (1.5+0.5+0.5+1.5)/4 = 1.0
    assert last(compute(data, "ts_mad(close, 4)")) == pytest.approx(1.0)
    # 常数序列偏差为 0；满窗之前缺失
    flat = bars([5.0] * 5)
    result = compute(flat, "ts_mad(close, 3)")
    assert result.iloc[:2].isna().all() and last(result) == 0.0
    # 与「滚动均值的再平均」不是同一个数
    assert last(compute(data, "ts_mean(abs(close - ts_mean(close, 4)), 4)")) != pytest.approx(1.0)


def test_cum_sum_and_obv():
    data = bars([1.0, 2.0, 3.0], volume=[10.0, 20.0, 30.0])
    assert list(compute(data, "cum_sum(volume)")) == [10.0, 30.0, 60.0]
    # 缺失按 0 累加，累计值不回退
    holed = bars([1.0, np.nan, 3.0], volume=[10.0, 20.0, 30.0])
    assert list(compute(holed, "cum_sum(volume)")) == [10.0, 30.0, 60.0]
    # OBV：涨加量、跌减量、平不动
    up = bars([1.0, 2.0, 3.0, 3.0], volume=[5.0, 6.0, 7.0, 8.0])
    assert list(compute(up, expr("OBV")).fillna(0)) == [0.0, 6.0, 13.0, 13.0]


def test_rsi_on_monotone_series_is_100():
    data = bars(np.linspace(10.0, 30.0, 40))
    assert last(compute(data, expr("RSI"))) == pytest.approx(100.0)
    falling = bars(np.linspace(30.0, 10.0, 40))
    assert last(compute(falling, expr("RSI"))) == pytest.approx(0.0)


def test_bias_and_wr_edges():
    assert last(compute(bars([7.0] * 30), expr("BIAS"))) == pytest.approx(0.0)
    # 当日收盘即窗口最高价 → 威廉指标 0
    rising = bars(np.arange(1.0, 31.0), high=np.arange(1.0, 31.0), low=np.arange(1.0, 31.0))
    assert last(compute(rising, expr("WR"))) == pytest.approx(0.0)


def test_psy_counts_up_days():
    # 上下交替：n=4 的窗口里 2 天上涨
    close = [10.0]
    for index in range(20):
        close.append(close[-1] * (1.02 if index % 2 == 0 else 0.98))
    assert last(compute(bars(close), expr("PSY", n=4))) == pytest.approx(50.0)


def test_std_tdx_uses_sample_std():
    rng = np.random.default_rng(2)
    data = bars(rng.normal(size=40).cumsum() + 50)
    sample = data["close"].rolling(10, min_periods=10).std(ddof=1)
    population = data["close"].rolling(10, min_periods=10).std(ddof=0)
    assert np.allclose(compute(data, expr("STD_TDX", n=10)).dropna(), sample.dropna())
    assert not np.allclose(compute(data, expr("STD_TDX", n=10)).dropna(), population.dropna())


def test_boll_and_taq_channels():
    rng = np.random.default_rng(9)
    data = bars(rng.normal(size=40).cumsum() + 30)
    mean = data["close"].rolling(20, min_periods=20).mean()
    std = data["close"].rolling(20, min_periods=20).std(ddof=0)
    assert np.allclose(compute(data, expr("BOLL_UP")).dropna(), (mean + 2 * std).dropna())
    assert np.allclose(compute(data, expr("BOLL_DN")).dropna(), (mean - 2 * std).dropna())
    assert np.allclose(compute(data, expr("BOLL_MID")).dropna(), mean.dropna())
    assert np.allclose(compute(data, expr("TAQ_UP")).dropna(),
                       data["high"].rolling(20, min_periods=20).max().dropna())


def test_atr_matches_hand_computation():
    close = np.array([10.0, 11.0, 10.5, 12.0, 11.5, 13.0])
    high = close + 0.5
    low = close - 0.5
    data = bars(close, high=high, low=low)
    previous = np.concatenate([[np.nan], close[:-1]])
    true_range = np.maximum.reduce([high - low, np.abs(high - previous), np.abs(low - previous)])
    expected = pd.Series(true_range).rolling(3, min_periods=3).mean()
    assert np.allclose(compute(data, expr("ATR", n=3)).dropna(), expected.dropna())


def test_aroon_hits_100_on_new_high():
    close = np.array([5.0, 4.0, 6.0, 7.0, 9.0])
    high = close + 0.2
    low = close - 0.2
    data = bars(close, high=high, low=low)
    # 当日创窗口新高 → AroonUp = 100；最低价在 5 天窗里的第 2 行（距当日 3 行）→ (5−3)/5 = 40
    assert last(compute(data, expr("AroonUp", n=5))) == pytest.approx(100.0)
    assert last(compute(data, expr("AroonDown", n=5))) == pytest.approx(40.0)


def test_dmi_family_runs_with_sane_range():
    rng = np.random.default_rng(4)
    close = 20 + np.cumsum(rng.normal(0, 0.3, 120))
    high = close + 0.4
    low = close - 0.4
    data = bars(close, high=high, low=low)
    pdi = compute(data, expr("PDI")).dropna()
    mdi = compute(data, expr("MDI")).dropna()
    adx = compute(data, expr("ADX")).dropna()
    assert ((pdi >= 0) & (pdi <= 100)).all() and ((mdi >= 0) & (mdi <= 100)).all()
    assert ((adx >= 0) & (adx <= 100)).all()


def test_foreign_calls_bind_to_our_fields():
    """外部写法 ATR($close,$high,$low,10) 要按名字和参数绑定成本库表达式。"""
    params = indicators.bind("ATR", ["$close", "$high", "$low", "10"])
    # 窗口必须是整数：绑定出来给 float 会在求值时报「窗口必须是正整数」
    assert params == {"n": 10}
    expression = indicators.render("ATR", params)
    assert "high - low" in expression and expression.endswith(", 10)")
    # 参数位含义不一致必须报错，不能默默算成别的指标
    with pytest.raises(indicators.IndicatorError):
        indicators.bind("ATR", ["$high", "$close", "$low", "10"])
    # 个数不对也报错
    with pytest.raises(indicators.IndicatorError):
        indicators.bind("RSI", ["$close"])
    # 口径待确认的条目拒绝绑定
    with pytest.raises(indicators.IndicatorError):
        indicators.bind("MoneyFlow", ["$close", "$volume", "$vwap", "20"])


def test_expand_rewrites_known_calls_and_keeps_unknown():
    text = "rank(ATR($close, $high, $low, 10)) / (RSI($close, 6) + 1)"
    expanded, unresolved = indicators.expand(text)
    assert unresolved == []
    assert "$close" not in expanded and "ATR(" not in expanded and "RSI(" not in expanded
    from ashare_ops import analyze

    assert not analyze(expanded).error
    assert not analyze(expanded).unknown_functions
    # 不认识的指标名保持原样，交给缺口清单
    kept, missing = indicators.expand("FooIndex($close, 10)")
    assert kept == "FooIndex($close, 10)" and missing == ["FooIndex"]


def test_expansion_report_is_written(tmp_path):
    target = tmp_path / "report.json"
    document = tmp_path / "docs.md"
    result = subprocess.run([sys.executable, str(ROOT / "tools" / "indicator_expand.py"),
                             "--json", str(target), "--report", str(document)],
                            cwd=ROOT, capture_output=True, text=True,
                            env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(ROOT / "src")})
    assert result.returncode == 0, result.stderr[-500:]
    assert "ok=" in result.stdout
    data = json.loads(target.read_text(encoding="utf-8"))
    assert len(data["indicators"]) >= 40
    assert "技术指标" in document.read_text(encoding="utf-8")
