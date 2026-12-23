"""截面算子：rank / zscore（按交易日分组，跨股票比较）。

与时序算子严格区分：rank 是「同一天里谁排前面」，ts_rank 是「这只股票在过去 d 天里排第几」。
写反了结果完全变样，但两边都不会报错，所以两者在注册表里分开登记、各自有测试。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .panel import Context, align


def _by_date(ctx: Context, x) -> pd.Series:
    if isinstance(x, str):
        return ctx.series(x)
    if isinstance(x, pd.Series):
        return x.astype("float64")
    raise TypeError("截面算子的第一个参数必须是字段名或序列")


def rank(ctx: Context, x) -> pd.Series:
    """截面分位：当日横截面从 0 到 1 均匀分布；缺失不参与排名，结果仍缺失。"""
    values = _by_date(ctx, x)
    grouped = values.groupby(ctx.panel["date"], dropna=True)
    ranked = grouped.rank(method="average", pct=True)
    return align(ranked, ctx.panel)


def zscore(ctx: Context, x) -> pd.Series:
    """截面标准化：当日减去截面均值再除以截面标准差（总体口径）；当日有效样本 <2 时为缺失。"""
    values = _by_date(ctx, x)
    grouped = values.groupby(ctx.panel["date"])
    count = grouped.transform("count")
    mean = grouped.transform("mean")
    std = grouped.transform(lambda column: column.std(ddof=0))
    standardized = (values - mean) / std.where(std > 0)
    return align(standardized.where(count >= 2), ctx.panel)


def winsorize(ctx: Context, x, lower: float = 0.01, upper: float = 0.99) -> pd.Series:
    """截面去极值：按当日横截面的 lower/upper 分位截断（默认 1%/99%）。

    分位法固定为 pandas 的 linear；不隐式做中性化或标准化。
    """
    values = _by_date(ctx, x)
    grouped = values.groupby(ctx.panel["date"])
    low = grouped.transform(lambda column: column.quantile(lower))
    high = grouped.transform(lambda column: column.quantile(upper))
    clipped = values.clip(lower=low, upper=high)
    return align(clipped, ctx.panel)


REGISTRY = {"rank": rank, "zscore": zscore, "winsorize": winsorize}
