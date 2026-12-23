"""统计与回归算子：ols_slope / ols_resid / correlation / ts_median。

实现走「矩法定式」而不是 rolling.apply：
    beta = (E[xy] - E[x]E[y]) / (E[x^2] - E[x]^2)
    alpha = E[y] - beta * E[x]
这样 300 只 × 1600 交易日（约 50 万行）也不会慢，且与 lstsq 结果一致（见 tests）。

两种残差口径必须分清，表达式结构决定用哪一种：
  * pointwise（本实现，ols_resid 默认）：对每个 t，用它自己那段窗口的拟合算 t 点的残差，
    输出一条与面板等长的残差序列；`stddev(ols_resid(...), d)` 即对这条序列再滚动求波动。
  * windowwise：每段窗口只出一个数（窗内残差标准差）= sqrt(var_y - beta^2 * var_x)，
    可用 ts_std / ols_slope 组合得到，不需要专门算子。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .panel import Context, ContractError, align
from .time_ops import _ordered, _roll, _window


def correlation(ctx: Context, x, y, d: int) -> pd.Series:
    work, left = _ordered(ctx, x)
    _, right = _ordered(ctx, y)
    window = _window(d)
    mean_l = _roll(work, left, window, "mean")
    mean_r = _roll(work, right, window, "mean")
    cov = _roll(work, left * right, window, "mean") - mean_l * mean_r
    var_l = _roll(work, left * left, window, "mean") - mean_l * mean_l
    var_r = _roll(work, right * right, window, "mean") - mean_r * mean_r
    denominator = np.sqrt((var_l * var_r).clip(lower=0.0))
    return align(cov / denominator.where(denominator > 0), ctx.panel)


def ols_slope(ctx: Context, y, x, d: int) -> pd.Series:
    work, dependent = _ordered(ctx, y)
    _, independent = _ordered(ctx, x)
    window = _window(d)
    mean_y = _roll(work, dependent, window, "mean")
    mean_x = _roll(work, independent, window, "mean")
    covariance = _roll(work, dependent * independent, window, "mean") - mean_y * mean_x
    variance_x = _roll(work, independent * independent, window, "mean") - mean_x * mean_x
    return align(covariance / variance_x.where(variance_x > 0), ctx.panel)


def ols_resid(ctx: Context, y, x, d: int) -> pd.Series:
    work, dependent = _ordered(ctx, y)
    _, independent = _ordered(ctx, x)
    window = _window(d)
    mean_y = _roll(work, dependent, window, "mean")
    mean_x = _roll(work, independent, window, "mean")
    covariance = _roll(work, dependent * independent, window, "mean") - mean_y * mean_x
    variance_x = _roll(work, independent * independent, window, "mean") - mean_x * mean_x
    beta = covariance / variance_x.where(variance_x > 0)
    alpha = mean_y - beta * mean_x
    residuals = dependent - (alpha + beta * independent)
    return align(residuals, ctx.panel)


def ts_var(ctx: Context, x, d: int, ddof: int = 0) -> pd.Series:
    """滚动方差，默认总体方差（ddof=0），与 ts_std 的默认口径一致。"""
    work, values = _ordered(ctx, x)
    return align(_roll(work, values, _window(d), "var", ddof=ddof), ctx.panel)


def ts_mad(ctx: Context, x, d: int) -> pd.Series:
    """窗口内平均绝对偏差（通达信 AVEDEV）：对窗口均值取绝对离差再平均。

    与「先算滚动均值再滚动取均值」不同——那个式子会混入相邻窗口的均值，
    偏差口径完全不同，CCI 一类指标必须用这一个。
    """
    work, values = _ordered(ctx, x)
    window = _window(d)

    def deviation(block: np.ndarray) -> float:
        if not np.isfinite(block).all():
            return np.nan
        return float(np.mean(np.abs(block - block.mean())))

    grouped = values.groupby(work["code"], sort=False)
    rolled = grouped.rolling(window, min_periods=window).apply(deviation, raw=True)
    rolled.index = rolled.index.droplevel(0)
    return align(rolled.reindex(work.index), ctx.panel)


def ts_skew(ctx: Context, x, d: int) -> pd.Series:
    """滚动偏度（无偏估计，pandas bias=False）；窗口内有效值不足或方差为 0 时缺失。"""
    work, values = _ordered(ctx, x)
    rolled = values.groupby(work["code"], sort=False).rolling(_window(d), min_periods=_window(d)).skew()
    rolled.index = rolled.index.droplevel(0)
    return align(rolled.reindex(work.index), ctx.panel)


def ts_kurt(ctx: Context, x, d: int) -> pd.Series:
    """滚动超额峰度（正态为 0，pandas bias=False）。"""
    work, values = _ordered(ctx, x)
    rolled = values.groupby(work["code"], sort=False).rolling(_window(d), min_periods=_window(d)).kurt()
    rolled.index = rolled.index.droplevel(0)
    return align(rolled.reindex(work.index), ctx.panel)


def _time_regression(block, kind):
    """窗口内 y 对时间序号 x=1..d 的回归结果（斜率 / 最新点残差 / R²）。

    与 Qlib 的 Slope / Resi / Rsquare 口径一致：自变量是最新点取 d、最旧点取 1 的窗口序号；
    残差取窗口最后一个观测的残差；窗口内 y 无波动时 R² 给缺失。
    """
    if not np.isfinite(block).all():
        return np.nan
    count = len(block)
    x = np.arange(1.0, count + 1.0)
    sx, sx2 = float(x.sum()), float((x * x).sum())
    sy, sy2 = float(block.sum()), float((block * block).sum())
    sxy = float((x * block).sum())
    denominator = count * sx2 - sx * sx
    if denominator == 0:
        return np.nan
    slope = (count * sxy - sx * sy) / denominator
    if kind == "slope":
        return float(slope)
    if kind == "resi":
        intercept = sy / count - slope * sx / count
        return float(block[-1] - (slope * count + intercept))
    spread = denominator * (count * sy2 - sy * sy)
    if spread <= 0:
        return np.nan
    return float((count * sxy - sx * sy) ** 2 / spread)


def _time_regression_op(ctx: Context, x, d: int, kind: str) -> pd.Series:
    work, values = _ordered(ctx, x)
    window = _window(d)
    rolled = values.groupby(work["code"], sort=False).rolling(
        window, min_periods=window).apply(lambda block: _time_regression(block, kind), raw=True)
    rolled.index = rolled.index.droplevel(0)
    return align(rolled.reindex(work.index), ctx.panel)


def ts_slope(ctx: Context, x, d: int) -> pd.Series:
    """x 对时间序号的滚动回归斜率（单变量，含截距）。"""
    return _time_regression_op(ctx, x, d, "slope")


def ts_resi(ctx: Context, x, d: int) -> pd.Series:
    """x 对时间序号滚动回归后，窗口最新一点的残差。"""
    return _time_regression_op(ctx, x, d, "resi")


def ts_rsquare(ctx: Context, x, d: int) -> pd.Series:
    """x 对时间序号滚动回归的 R²；窗口内 x 无波动时缺失。"""
    return _time_regression_op(ctx, x, d, "rsquare")


def ols_rsquare(ctx: Context, y, x, d: int) -> pd.Series:
    """滚动单因子回归的拟合优度 R²；无截距时不能用 corr² 近似，这里与 ols_slope 同截距。"""
    work, dependent = _ordered(ctx, y)
    _, independent = _ordered(ctx, x)
    window = _window(d)
    mean_y = _roll(work, dependent, window, "mean")
    mean_x = _roll(work, independent, window, "mean")
    covariance = _roll(work, dependent * independent, window, "mean") - mean_y * mean_x
    variance_x = _roll(work, independent * independent, window, "mean") - mean_x * mean_x
    variance_y = _roll(work, dependent * dependent, window, "mean") - mean_y * mean_y
    denominator = (variance_x * variance_y).where((variance_x > 0) & (variance_y > 0))
    return align((covariance * covariance / denominator).clip(upper=1.0), ctx.panel)


def resid_std(ctx: Context, y, x, d: int) -> pd.Series:
    """窗口内残差标准差（windowwise 口径）：sqrt(var_y - beta^2 * var_x)，ddof=0。

    这是「一段窗口只出一个数」的口径，与 ols_resid（pointwise 序列）不同。
    实测：既有 IVOL_60_MKT 真值用的就是这个口径（吻合到 1e-13）。
    """
    work, dependent = _ordered(ctx, y)
    _, independent = _ordered(ctx, x)
    window = _window(d)
    mean_y = _roll(work, dependent, window, "mean")
    mean_x = _roll(work, independent, window, "mean")
    mean_yy = _roll(work, dependent * dependent, window, "mean")
    mean_xx = _roll(work, independent * independent, window, "mean")
    covariance = _roll(work, dependent * independent, window, "mean") - mean_y * mean_x
    variance_y = mean_yy - mean_y * mean_y
    variance_x = mean_xx - mean_x * mean_x
    beta = covariance / variance_x.where(variance_x > 0)
    residual_variance = (variance_y - beta * beta * variance_x).clip(lower=0.0)
    return align(np.sqrt(residual_variance), ctx.panel)


def ts_median(ctx: Context, x, d: int) -> pd.Series:
    work, values = _ordered(ctx, x)
    return align(_roll(work, values, _window(d), "median"), ctx.panel)


def ts_count(ctx: Context, x, d: int) -> pd.Series:
    """窗口内非缺失观测个数（事件型因子用它数「出现几次」，如分红次数）。"""
    work, values = _ordered(ctx, x)
    window = _window(d)
    counted = _roll(work, values.notna().astype("float64"), window, "sum")
    return align(counted, ctx.panel)


REGISTRY = {
    "ts_count": ts_count,
    "resid_std": resid_std,
    "correlation": correlation,
    "ols_slope": ols_slope,
    "ols_resid": ols_resid,
    "ts_median": ts_median,
    "ols_rsquare": ols_rsquare,
    "ts_var": ts_var,
    "ts_mad": ts_mad,
    "ts_skew": ts_skew,
    "ts_kurt": ts_kurt,
    "ts_slope": ts_slope,
    "ts_resi": ts_resi,
    "ts_rsquare": ts_rsquare,
}


def _vector_stat(x, how, length=None):
    def reduce_one(values):
        if not isinstance(values,(list,tuple,np.ndarray)):
            if pd.isna(values):
                return np.nan
            raise ValueError('需要同一时点的数值向量')
        if np.ndim(values)!=1 or (length and len(values)!=length):
            raise ValueError('向量维度不符')
        s = pd.Series(values,dtype=float)
        if s.empty or not np.isfinite(s).all():
            return np.nan
        return s.std(ddof=0) if how=='std' else getattr(s,how)()
    return x.map(reduce_one).astype(float)


def vector_std(ctx, x):
    return _vector_stat(x, 'std')


def vector_mean(ctx, x):
    return _vector_stat(x, 'mean')


def peer_median25(ctx, x):
    return _vector_stat(x, 'median',25)

def _multi_residual(panel, y, x, d):
    out = pd.Series(np.nan,index=panel.index,dtype=float)
    dim = None
    for _, part in panel.sort_values(['code','date']).groupby('code'):
        rows = []
        for v in x.loc[part.index]:
            if isinstance(v,(list,tuple,np.ndarray)):
                if np.ndim(v)!=1 or len(v)<2 or len(v)+1>=d or (dim is not None and len(v)!=dim):
                    raise ValueError('多因子收益维度不一致或回归自由度不足')
                dim = len(v)
                rows.append(v)
            elif pd.isna(v):
                rows.append(None)
            else:
                raise ValueError('多因子收益不能是单列标量')
        if dim is None:
            continue
        X = np.asarray([[1.0,*(v if v is not None else [np.nan]*dim)] for v in rows],dtype=float)
        Y = y.loc[part.index].to_numpy(dtype=float)
        for stop in range(d,len(part)+1):
            A, b = X[stop-d:stop], Y[stop-d:stop]
            if np.isfinite(A).all() and np.isfinite(b).all():
                coef, _, rank, _ = np.linalg.lstsq(A,b,rcond=None)
                if rank==dim+1:
                    out.loc[part.index[stop-1]] = b[-1]-A[-1]@coef
    return out


def multi_resid(ctx,y,x,d):
    return _multi_residual(ctx.panel,y,x,d)
