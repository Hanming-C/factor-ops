"""分组算子：行业均值 / 行业中位数 / 分组排名 / 中性化。

分组的语义写死为「同一交易日 × 同一分组」，两类都要对上：
  * 截面维度：同一天内、同行业内比较（industry_mean 是当日同业的均值，不是全样本均值）；
  * 分组字段是分类值（如 industry），不参与数值转换。

分组字段缺失的行一律返回缺失，不并入「其它」组——并入会把不同行业混成一个基准。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .panel import Context, align, require


def _values(ctx: Context, x) -> pd.Series:
    if isinstance(x, str):
        return ctx.series(x)
    if isinstance(x, pd.Series):
        return x.astype("float64")
    raise TypeError("分组算子的第一个参数必须是字段名或序列")


def _groups(ctx: Context, group) -> pd.Series:
    series = ctx.raw(group) if isinstance(group, str) else group
    return series.astype("object").where(series.notna())


def _transform(ctx: Context, x, group, how: str) -> pd.Series:
    values = _values(ctx, x)
    groups = _groups(ctx, group)
    frame = pd.DataFrame({"date": ctx.panel["date"], "group": groups, "value": values})
    grouped = frame.groupby(["date", "group"], dropna=True)["value"]
    result = getattr(grouped, "transform")(how)
    result = result.where(frame["group"].notna())
    return align(result.astype("float64"), ctx.panel)


def industry_mean(ctx: Context, x, group="industry") -> pd.Series:
    return _transform(ctx, x, group, "mean")


def industry_median(ctx: Context, x, group="industry") -> pd.Series:
    return _transform(ctx, x, group, "median")


def neutralize(ctx: Context, x, group="industry") -> pd.Series:
    """行业内去均值（行业中性化的一步；横截面标准化另用 zscore）。"""
    values = _values(ctx, x)
    return align(values - industry_mean(ctx, x, group), ctx.panel)


def group_rank(ctx: Context, x, group="industry") -> pd.Series:
    """组内截面分位（同一天、同行业），0–1；缺失不参与排名。"""
    values = _values(ctx, x)
    groups = _groups(ctx, group)
    frame = pd.DataFrame({"date": ctx.panel["date"], "group": groups, "value": values})
    ranked = frame.groupby(["date", "group"], dropna=True)["value"].rank(method="average", pct=True)
    ranked = ranked.where(frame["group"].notna())
    return align(ranked.astype("float64"), ctx.panel)


REGISTRY = {
    "industry_mean": industry_mean,
    "industry_median": industry_median,
    "neutralize": neutralize,
    "group_rank": group_rank,
}
