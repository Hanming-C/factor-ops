"""Full-window statistics. Keep labels until the final reindex."""
import numpy as np
import pandas as pd

from .panel import Context, align
from .time_ops import _ordered, _window


def covariance(ctx: Context, x, y, d: int) -> pd.Series:
    window = _window(d)
    work, left = _ordered(ctx, x)
    _, right = _ordered(ctx, y)
    result = pd.Series(np.nan, index=work.index, dtype=float)
    for _, part in work.groupby('code', sort=False):
        idx = part.index
        result.loc[idx] = left.loc[idx].rolling(window, min_periods=window).cov(right.loc[idx], ddof=1)
    return align(result, ctx.panel)


def _apply(ctx, x, d, reducer):
    window = _window(d)
    work, series = _ordered(ctx, x)
    result = series.groupby(work['code'], sort=False).transform(
        lambda col: col.rolling(window, min_periods=window).apply(reducer, raw=True))
    return align(result, ctx.panel)


def decay_linear(ctx: Context, x, d: int) -> pd.Series:
    window = _window(d)
    if window > len(ctx.panel):
        return pd.Series(np.nan, index=ctx.panel.index, dtype=float)
    weights = np.arange(1., window+1.)
    return _apply(ctx, x, window, lambda col: np.dot(col, weights)/weights.sum())


def ts_product(ctx: Context, x, d: int) -> pd.Series:
    return _apply(ctx, x, d, np.prod)


def scale(ctx: Context, x, a: float = 1.0) -> pd.Series:
    values = ctx.series(x) if isinstance(x, str) else x.astype(float)
    total = values.abs().groupby(ctx.panel['date']).transform('sum')
    return (values * float(a) / total.where(total > 0)).where(total > 0, values * 0.)
