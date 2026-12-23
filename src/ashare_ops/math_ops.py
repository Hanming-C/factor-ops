"""逐元素数学算子：abs / sqrt / log / max。

口径：
  * 缺失传播：任一侧缺失则结果为缺失，不做填充。
  * sqrt 对负数返回缺失；log 仅对 >0 定义，<=0 返回缺失。
  * max 为逐元素比较，不是窗口最大值（窗口最大是 ts_max）。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .panel import Context, ContractError


def _as_series(ctx: Context, x) -> pd.Series:
    if isinstance(x, str):
        return ctx.series(x)
    if isinstance(x, pd.Series):
        return x.astype("float64")
    return pd.Series(np.asarray(x, dtype="float64"), index=ctx.panel.index)


def absolute(ctx: Context, x) -> pd.Series:
    return _as_series(ctx, x).abs()


def sqrt(ctx: Context, x) -> pd.Series:
    values = _as_series(ctx, x)
    return np.sqrt(values.where(values >= 0))


def log(ctx: Context, x) -> pd.Series:
    values = _as_series(ctx, x)
    return np.log(values.where(values > 0))


def maximum(ctx: Context, x, y) -> pd.Series:
    left = _as_series(ctx, x)
    right = _as_series(ctx, y) if not np.isscalar(y) else y
    with np.errstate(invalid="ignore"):
        return pd.Series(np.maximum(left.to_numpy(dtype="float64"), np.asarray(right, dtype="float64")), index=left.index)


def power(ctx: Context, x, a) -> pd.Series:
    """逐元素幂：负底数配非整数指数在实数域无定义，返回缺失而不是复数。"""
    values = _as_series(ctx, x)
    if isinstance(a, bool) or not isinstance(a, (int, float)):
        raise ContractError("E_BAD_PARAM: 幂指数必须是数值常量，收到 " + repr(a))
    with np.errstate(invalid="ignore", divide="ignore"):
        result = np.power(values.to_numpy(dtype="float64"), float(a))
    return pd.Series(result, index=values.index)


def signed_power(ctx: Context, x, a) -> pd.Series:
    """保号幂：sign(x)·|x|^a，负值不会被抹成缺失，也不会变成复数。"""
    values = _as_series(ctx, x)
    if isinstance(a, bool) or not isinstance(a, (int, float)):
        raise ContractError("E_BAD_PARAM: 幂指数必须是数值常量，收到 " + repr(a))
    magnitude = np.power(np.abs(values.to_numpy(dtype="float64")), float(a))
    return pd.Series(np.sign(values.to_numpy(dtype="float64")) * magnitude, index=values.index)


def sign(ctx: Context, x) -> pd.Series:
    """符号函数：>-0 取 1、<0 取 -1、=0 取 0；缺失传播。"""
    values = _as_series(ctx, x)
    return np.sign(values)


def minimum(ctx: Context, x, y) -> pd.Series:
    left = _as_series(ctx, x)
    right = _as_series(ctx, y) if not np.isscalar(y) else y
    with np.errstate(invalid="ignore"):
        return pd.Series(np.minimum(left.to_numpy(dtype="float64"), np.asarray(right, dtype="float64")), index=left.index)


REGISTRY = {
    "abs": absolute,
    "sqrt": sqrt,
    "log": log,
    "max": maximum,
    "min": minimum,
    "sign": sign,
    "pow": power,
    "signed_power": signed_power,
}
