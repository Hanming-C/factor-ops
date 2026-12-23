"""时序算子：delay / ts_mean / ts_std / ts_max（可选 ts_min / ts_sum / delta）。

口径（三条钉死，写死在代码里）：
  1. 按 code 分组、按 date 升序滚动，禁止跨股票混窗；
  2. 滚动函数含当日，满窗口且窗口内全部有效才出值，否则缺失；
  3. delay 是「按交易日定位到第 t-d 行」，不是跳过缺失日。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .panel import Context, ContractError, align


def _ordered(ctx: Context, x):
    """返回 (已排序主键帧, 同序的数值序列)。x 可以是字段名或已对齐的 Series。"""
    if isinstance(x, str):
        work = ctx.sorted_frame([x])
        return work, work[x].astype("float64")
    if isinstance(x, pd.Series):
        work = ctx.sorted_frame()
        return work, x.reindex(work.index).astype("float64")
    raise ContractError("E_BAD_PARAM: 时序算子的第一个参数必须是字段名或序列")


def _window(window) -> int:
    if isinstance(window, bool) or not isinstance(window, (int, np.integer)):
        raise ContractError("E_BAD_PARAM: 窗口必须是正整数，收到 " + repr(window))
    if window <= 0:
        raise ContractError("E_BAD_PARAM: 窗口必须 > 0，收到 " + repr(window))
    return int(window)


def _roll(work: pd.DataFrame, values: pd.Series, window: int, how: str, **kwargs) -> pd.Series:
    grouped = values.groupby(work["code"], sort=False)
    rolled = getattr(grouped.rolling(window, min_periods=window), how)(**kwargs)
    rolled.index = rolled.index.droplevel(0)
    return rolled.reindex(work.index)


def delay(ctx: Context, x, d: int = 1) -> pd.Series:
    if isinstance(d, bool) or not isinstance(d, (int, np.integer)) or d < 0:
        raise ContractError("E_BAD_PARAM: delay 步长必须是非负整数，收到 " + repr(d))
    work, values = _ordered(ctx, x)
    return align(values.groupby(work["code"], sort=False).shift(int(d)), ctx.panel)


def delta(ctx: Context, x, d: int = 1) -> pd.Series:
    work, values = _ordered(ctx, x)
    return align(values - values.groupby(work["code"], sort=False).shift(_window(d)), ctx.panel)


def ts_mean(ctx: Context, x, d: int) -> pd.Series:
    work, values = _ordered(ctx, x)
    return align(_roll(work, values, _window(d), "mean"), ctx.panel)


def ts_std(ctx: Context, x, d: int, ddof: int = 0) -> pd.Series:
    work, values = _ordered(ctx, x)
    rolled = _roll(work, values, _window(d), "std", ddof=ddof)
    return align(rolled, ctx.panel)


def ts_max(ctx: Context, x, d: int) -> pd.Series:
    work, values = _ordered(ctx, x)
    return align(_roll(work, values, _window(d), "max"), ctx.panel)


def ts_min(ctx: Context, x, d: int) -> pd.Series:
    work, values = _ordered(ctx, x)
    return align(_roll(work, values, _window(d), "min"), ctx.panel)


def ts_sum(ctx: Context, x, d: int) -> pd.Series:
    work, values = _ordered(ctx, x)
    return align(_roll(work, values, _window(d), "sum"), ctx.panel)


def avg(ctx: Context, x, n: int = 2) -> pd.Series:
    """期初期末均值：(x_t + x_{t-n+1}) / 2；财务类因子用它做「期初与期末平均」。"""
    work, values = _ordered(ctx, x)
    window = _window(n)
    paired = values.groupby(work["code"], sort=False).shift(window - 1)
    return align((values + paired) / 2.0, ctx.panel)


def ts_rank(ctx: Context, x, d: int) -> pd.Series:
    """时序分位：当日值在过去 d 个交易日中的百分位（0–1，含当日）。"""
    work, values = _ordered(ctx, x)
    window = _window(d)
    grouped = values.groupby(work["code"], sort=False)
    ranked = grouped.rolling(window, min_periods=window).rank(pct=True)
    ranked.index = ranked.index.droplevel(0)
    return align(ranked.reindex(work.index), ctx.panel)


# 表达式名 → 实现；stddev 与 ts_std 同口径后才允许做别名
REGISTRY = {
    "delay": delay,
    "delta": delta,
    "ts_mean": ts_mean,
    "ts_std": ts_std,
    "stddev": ts_std,
    "ts_max": ts_max,
    "ts_min": ts_min,
    "ts_sum": ts_sum,
    "avg": avg,
    "ts_rank": ts_rank,
}
