"""目标端（AgentMatrix factor_lab）缺失算子的**加法式**实现。

这里是给上游 `research_core/factor_lab/` 的一份新增文件，不是改动：编译器的
公式词汇表里还没有这些名字，算子库里有几个实现也没被接出来。本文件只补
「公式能写、库能算」这一段，语义一律按我们库里已登记口径来，不引入新解释。

统一约定（与上游既有算子的风格一致）：

* 入参是**长表**（列 `date` / `code` + 数值列），返回按原索引对齐的 `Series`；
* 时序算子按 `code` 分组、`date` 升序，`min_periods = 窗口`（不满窗不缩窗）；
* 截面算子按 `date` 分组；组内算子按 `(date, group)` 分组；
* 缺失就是缺失：不插值、不前向填充，NaN 参与比较时按各自的数学定义传播；
* 标准差一律 `ddof=0`（与上游 `ts_std` 一致）。

这些口径都能用 factor-ops 的引擎逐点复核（`tools/native_sync.py` 里的比对闸门），
不是"照着上游风格重写一遍就看不出差别"的那种实现。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = [
    "ts_median", "ts_count", "cross_sectional_zscore", "cross_sectional_winsorize",
    "group_mean", "group_median", "group_rank",
    "regression_residual", "multivariate_residual", "residual_std",
    "vector_std", "vector_mean", "vector_median_k",
    "max2", "min2",
]


def _prepare(df: pd.DataFrame, *columns: str, code_col: str = "code", date_col: str = "date"):
    """按 code/date 排序后的工作副本 + 相对原索引的位置，保证返回能与入参对齐。"""
    missing = [name for name in (*columns, code_col, date_col) if name not in df.columns]
    if missing:
        raise ValueError("缺少列：" + ", ".join(missing))
    ordered = df.sort_values([code_col, date_col], kind="mergesort")
    return ordered, ordered.groupby(code_col, sort=False)


def _align(values, df: pd.DataFrame):
    return pd.Series(np.asarray(values, dtype=float), index=df.index).reindex(df.index)


def _window(value) -> int:
    window = int(np.floor(float(value)))
    if window < 1:
        raise ValueError("window 必须 ≥ 1")
    return window


# ── 时序（按 code 分组） ───────────────────────────────────────────────

def ts_median(df: pd.DataFrame, value_col: str, window, *, code_col: str = "code") -> pd.Series:
    """滚动中位数，满窗才出值。"""
    window = _window(window)
    ordered, groups = _prepare(df, value_col, code_col=code_col)
    values = groups[value_col].transform(
        lambda column: column.rolling(window, min_periods=window).median())
    return _align(values.to_numpy(), ordered).reindex(df.index)


def ts_count(df: pd.DataFrame, value_col: str, window, *, code_col: str = "code") -> pd.Series:
    """窗口内**非缺失**观测个数（事件型因子用它数「出现几次」），不满窗不给值。"""
    window = _window(window)
    ordered, groups = _prepare(df, value_col, code_col=code_col)
    present = groups[value_col].transform(lambda column: column.notna().astype(float))
    counted = pd.Series(present, index=ordered.index).groupby(
        ordered[code_col], sort=False).transform(lambda column: column.rolling(window, min_periods=window).sum())
    return counted.reindex(df.index)


# ── 截面（按 date 分组） ───────────────────────────────────────────────

def cross_sectional_zscore(df: pd.DataFrame, value_col: str, window=None, *,
                           date_col: str = "date") -> pd.Series:
    """截面标准化：当日减截面均值再除以截面总体标准差；当日有效样本 < 2 或标准差为 0 时为缺失。"""
    grouped = df.groupby(date_col, sort=False)[value_col]
    count = grouped.transform("count")
    mean = grouped.transform("mean")
    std = grouped.transform(lambda column: column.std(ddof=0))
    standardized = (df[value_col] - mean) / std.where(std > 0)
    return standardized.where(count >= 2)


def cross_sectional_winsorize(df: pd.DataFrame, value_col: str, window=None, *,
                              lower: float = 0.01, upper: float = 0.99, date_col: str = "date") -> pd.Series:
    """截面按当日分位截断（分位法 linear），不做中性化或标准化。"""
    grouped = df.groupby(date_col, sort=False)[value_col]
    low = grouped.transform(lambda column: column.quantile(lower))
    high = grouped.transform(lambda column: column.quantile(upper))
    return df[value_col].clip(lower=low, upper=high)


# ── 组内（按 (date, group) 分组） ──────────────────────────────────────

def _group_transform(df: pd.DataFrame, value_col: str, group_col: str, how: str,
                     date_col: str = "date") -> pd.Series:
    if group_col not in df.columns:
        raise ValueError(f"缺少分组列：{group_col}")
    grouped = df.groupby([date_col, group_col], sort=False)[value_col]
    if how == "rank":
        out = grouped.rank(method="average", pct=True)
    else:
        out = grouped.transform(how)
    return pd.Series(out, index=df.index).reindex(df.index)


def group_mean(df: pd.DataFrame, value_col: str, group_col: str, *, date_col: str = "date") -> pd.Series:
    """组内均值（同一交易日内按分组列取均值）。"""
    return _group_transform(df, value_col, group_col, "mean", date_col=date_col)


def group_median(df: pd.DataFrame, value_col: str, group_col: str, *, date_col: str = "date") -> pd.Series:
    """组内中位数。"""
    return _group_transform(df, value_col, group_col, "median", date_col=date_col)


def group_rank(df: pd.DataFrame, value_col: str, group_col: str, *, date_col: str = "date") -> pd.Series:
    """组内百分比排名（pct，平均法并列）。"""
    return _group_transform(df, value_col, group_col, "rank", date_col=date_col)


# ── 回归（按 code 分组，满窗） ─────────────────────────────────────────

def regression_residual(df: pd.DataFrame, y_col: str, x_col: str, window, *,
                        code_col: str = "code") -> pd.Series:
    """单因子滚动回归的**当日残差**：每只股票取满窗 OLS（含截距），输出窗口末端残差。

    与库内既有的 ``rolling_regression_residual``（宽表口径、窗口内允许少量缺失）不同，
    这里要求满窗且窗口内全部有限——与 factor-ops 的 ``ols_resid`` 逐点一致。
    """
    window = _window(window)
    ordered, _ = _prepare(df, y_col, x_col, code_col=code_col)
    y = ordered[y_col].to_numpy(dtype=float)
    x = ordered[x_col].to_numpy(dtype=float)
    codes = ordered[code_col].to_numpy()
    out = np.full(len(ordered), np.nan, dtype=float)
    start = 0
    while start < len(ordered):
        stop = start
        while stop + 1 < len(ordered) and codes[stop + 1] == codes[start]:
            stop += 1
        for end in range(start + window - 1, stop + 1):
            yw = y[end - window + 1: end + 1]
            xw = x[end - window + 1: end + 1]
            if not (np.isfinite(yw).all() and np.isfinite(xw).all()):
                continue
            design = np.column_stack([np.ones(window), xw])
            coefficients, _, rank, _ = np.linalg.lstsq(design, yw, rcond=None)
            if rank == 2:
                out[end] = y[end] - float(design[-1] @ coefficients)
        start = stop + 1
    return pd.Series(out, index=ordered.index).reindex(df.index)


def residual_std(df: pd.DataFrame, y_col: str, x_col: str, window, *,
                 code_col: str = "code") -> pd.Series:
    """窗口内残差标准差（windowwise 口径）：sqrt(var_y - beta^2 * var_x)，ddof=0。"""
    window = _window(window)
    ordered, groups = _prepare(df, y_col, x_col, code_col=code_col)
    mean_y = groups[y_col].transform(lambda c: c.rolling(window, min_periods=window).mean())
    mean_x = groups[x_col].transform(lambda c: c.rolling(window, min_periods=window).mean())
    mean_yy = ordered[y_col].pow(2).groupby(ordered[code_col], sort=False).transform(
        lambda c: c.rolling(window, min_periods=window).mean())
    mean_xx = ordered[x_col].pow(2).groupby(ordered[code_col], sort=False).transform(
        lambda c: c.rolling(window, min_periods=window).mean())
    mean_xy = (ordered[y_col] * ordered[x_col]).groupby(ordered[code_col], sort=False).transform(
        lambda c: c.rolling(window, min_periods=window).mean())
    covariance = mean_xy - mean_y * mean_x
    variance_y = (mean_yy - mean_y * mean_y).clip(lower=0.0)
    variance_x = (mean_xx - mean_x * mean_x).clip(lower=0.0)
    beta = covariance / variance_x.where(variance_x > 0)
    residual_variance = (variance_y - beta * beta * variance_x).clip(lower=0.0)
    return np.sqrt(residual_variance).reindex(df.index)


def multivariate_residual(df: pd.DataFrame, y_col: str, x_col: str, window, *,
                          code_col: str = "code") -> pd.Series:
    """多因子滚动回归的当日残差：``x_col`` 每行是一个**等维定序的多因子收益向量**。

    满窗且窗口内全部有限、设计矩阵满秩时才出值——与 factor-ops 的 ``multi_resid`` 一致。
    """
    window = _window(window)
    ordered, _ = _prepare(df, y_col, x_col, code_col=code_col)
    y = ordered[y_col].to_numpy(dtype=float)
    codes = ordered[code_col].to_numpy()
    vectors = list(ordered[x_col])
    dimension = None
    for value in vectors:
        if isinstance(value, (list, tuple, np.ndarray)):
            if dimension is None:
                dimension = len(value)
            elif len(value) != dimension:
                raise ValueError("多因子收益向量维度不一致")
        elif not (value is None or (isinstance(value, float) and np.isnan(value))):
            raise ValueError("多因子收益必须是向量列，不能是标量列")
    if dimension is None:
        return pd.Series(np.nan, index=df.index, dtype=float)
    if dimension + 1 >= window:
        raise ValueError("回归自由度不足：窗口必须大于因子个数 + 1")

    out = np.full(len(ordered), np.nan, dtype=float)
    start = 0
    while start < len(ordered):
        stop = start
        while stop + 1 < len(ordered) and codes[stop + 1] == codes[start]:
            stop += 1
        for end in range(start + window - 1, stop + 1):
            block = vectors[end - window + 1: end + 1]
            if any(not isinstance(v, (list, tuple, np.ndarray)) or len(v) != dimension for v in block):
                continue
            design = np.asarray([[1.0, *np.asarray(v, dtype=float)] for v in block], dtype=float)
            yw = y[end - window + 1: end + 1]
            if not (np.isfinite(design).all() and np.isfinite(yw).all()):
                continue
            coefficients, _, rank, _ = np.linalg.lstsq(design, yw, rcond=None)
            if rank == dimension + 1:
                out[end] = yw[-1] - float(design[-1] @ coefficients)
        start = stop + 1
    return pd.Series(out, index=ordered.index).reindex(df.index)


# ── 向量统计（同一时点的数值向量） ─────────────────────────────────────

def _vector_reduce(series: pd.Series, how: str, length: int | None = None) -> pd.Series:
    def reduce_one(values):
        if not isinstance(values, (list, tuple, np.ndarray)):
            return np.nan if values is None or (isinstance(values, float) and np.isnan(values)) else _fail(values)
        array = np.asarray(values, dtype=float)
        if array.ndim != 1 or (length is not None and len(array) != length):
            return np.nan
        if array.size == 0 or not np.isfinite(array).all():
            return np.nan
        if how == "std":
            return float(np.std(array, ddof=0))
        if how == "mean":
            return float(np.mean(array))
        return float(np.median(array))

    def _fail(value):
        raise ValueError("向量统计需要一个数值向量列，收到标量：" + repr(value))

    return series.map(reduce_one).astype(float)


def vector_std(df: pd.DataFrame, value_col: str, window=None) -> pd.Series:
    """同一时点向量的总体标准差（ddof=0）。"""
    return _vector_reduce(df[value_col], "std")


def vector_mean(df: pd.DataFrame, value_col: str, window=None) -> pd.Series:
    """同一时点向量的均值。"""
    return _vector_reduce(df[value_col], "mean")


def vector_median_k(df: pd.DataFrame, value_col: str, window=None, *, length: int = 25) -> pd.Series:
    """恰好 ``length`` 个元素的中位数（同行清单必须由上游按原文提供，不用行业代替）。"""
    return _vector_reduce(df[value_col], "median", length=length)


def peer_median25(df: pd.DataFrame, value_col: str, window=None) -> pd.Series:
    return vector_median_k(df, value_col, window, length=25)


# ── 逐元素 ────────────────────────────────────────────────────────────

def max2(left, right):
    """逐元素取大（NaN 传播，与 numpy.maximum 一致）。"""
    return np.maximum(left, right)


def min2(left, right):
    """逐元素取小（NaN 传播）。"""
    return np.minimum(left, right)
