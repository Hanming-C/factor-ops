"""逻辑算子：比较与条件选择。

返回布尔结论时统一给 1.0/0.0 浮点序列，任一侧缺失就返回缺失——
不把「无法判断」当成 0，避免条件分支把缺失悄悄变成某个分支的取值。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .math_ops import _as_series
from .panel import Context, ContractError

OPS = {
    ">": np.greater,
    ">=": np.greater_equal,
    "<": np.less,
    "<=": np.less_equal,
    "==": np.equal,
    "!=": np.not_equal,
}


def compare(ctx: Context, x, y, operator: str) -> pd.Series:
    """逐元素比较 → 1.0 / 0.0；缺失传播。"""
    if operator not in OPS:
        raise ContractError("E_BAD_PARAM: 不支持的比较 " + operator)
    left = _as_series(ctx, x)
    right = _as_series(ctx, y) if not np.isscalar(y) else y
    with np.errstate(invalid="ignore"):
        raw = OPS[operator](left.to_numpy(dtype="float64"), np.asarray(right, dtype="float64"))
    result = pd.Series(raw.astype("float64"), index=left.index)
    missing = left.isna() if np.isscalar(y) else (left.isna() | pd.Series(np.asarray(right), index=left.index).isna())
    return result.mask(missing)


def greater(ctx: Context, x, y) -> pd.Series:
    return compare(ctx, x, y, ">")


def less(ctx: Context, x, y) -> pd.Series:
    return compare(ctx, x, y, "<")


def if_else(ctx: Context, condition, when_true, when_false) -> pd.Series:
    """条件选择：condition>0 取 when_true，=0 取 when_false，缺失则缺失。"""
    if isinstance(condition, (bool, int, float)) and not isinstance(condition, pd.Series):
        return _as_series(ctx, when_true if float(condition) > 0 else when_false)
    flag = _as_series(ctx, condition) if not isinstance(condition, pd.Series) else condition.astype("float64")
    chosen = _as_series(ctx, when_true).where(flag > 0, _as_series(ctx, when_false))
    # 严格等于 0 之外的取值都按「非」。condition 为负是否算真由调用方决定，这里按 >0 判定
    return chosen.mask(flag.isna())


REGISTRY = {
    "greater": greater,
    "less": less,
    "if_else": if_else,
}
