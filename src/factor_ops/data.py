"""数据适配层：把原始面板整理成算子能用的字段。

实测口径（csi300_ohlc.parquet，300 只 × 2019-01..2026-08）：
  * turnover_rate 已是小数（中位数 0.0076 = 0.76%），不再除 100；
  * 成交额在 total_turnover 列，单位为元；
  * float_shares 不在该面板里 —— SIZE_FLOAT 类表达式应明确报 E_MISSING_FIELD。
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .panel import Context, require


def load_panel(path: str | Path, benchmark: str | Path | None = None) -> Context:
    panel = pd.read_parquet(path)
    panel["date"] = pd.to_datetime(panel["date"]).dt.normalize()
    panel["code"] = panel["code"].astype(str)

    if "total_turnover" in panel.columns and "amount" not in panel.columns:
        panel["amount"] = panel["total_turnover"]
    if "turnover_rate" in panel.columns and "turn" not in panel.columns:
        panel["turn"] = panel["turnover_rate"]

    ordered = panel.sort_values(["code", "date"], kind="mergesort")
    returns = ordered.groupby("code", sort=False)["close"].pct_change()
    if "is_suspended" in ordered.columns:
        returns = returns.mask(ordered["is_suspended"].fillna(False).astype(bool))
    panel["returns"] = returns.reindex(panel.index).astype("float64")
    if "amount" in panel.columns and "volume" in panel.columns:
        panel["vwap"] = panel["amount"] / panel["volume"].replace(0, np.nan)

    context = Context(panel)
    if benchmark is not None:
        context = attach_index_returns(context, benchmark)
    return context


def attach_index_returns(ctx: Context, benchmark: str | Path) -> Context:
    """把基准日收益广播到每个 (code, date) 行；交易日历不一致的行置缺失。"""
    index = pd.read_parquet(benchmark)
    index["date"] = pd.to_datetime(index["date"]).dt.normalize()
    level = index.sort_values("date").set_index("date")["close"]
    index_returns = level.pct_change()
    mapped = ctx.panel["date"].map(index_returns)
    return ctx.with_field("index_returns", mapped.astype("float64"))
