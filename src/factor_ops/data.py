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

from .panel import Context, ContractError, require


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


PIT_REQUIRED = ("code", "report_period", "ann_date")


def attach_pit_financials(ctx: Context, financials: pd.DataFrame, fields: list[str]) -> Context:
    """把财务报表按**公告日**对齐到面板（严禁用报告期）。

    financials: DataFrame[code, report_period, ann_date, <fields...>]
      * report_period 是报表所属期，ann_date 是公告日，两者不可混用；
      * 每日取「截至当日已公告的最新一期」，公告前一律缺失（防前视偏差）。

    返回新的 Context，财务字段以常规字段名暴露，可直接写进表达式。
    """
    missing = [column for column in PIT_REQUIRED if column not in financials.columns]
    if missing:
        raise ContractError("E_MISSING_FIELD: 财报缺列 " + str(missing))
    for name in fields:
        if name not in financials.columns:
            raise ContractError("E_MISSING_FIELD: 财报缺字段 " + name)

    statements = financials.loc[:, [*PIT_REQUIRED, *fields]].copy()
    statements["code"] = statements["code"].astype(str)
    statements["ann_date"] = pd.to_datetime(statements["ann_date"]).dt.normalize()
    statements = statements.dropna(subset=["ann_date"]).sort_values(["ann_date", "code"], kind="mergesort")

    left = ctx.panel[["date", "code"]].copy()
    left["date"] = pd.to_datetime(left["date"]).dt.normalize()
    left["code"] = left["code"].astype(str)
    left = left.sort_values(["date", "code"], kind="mergesort")

    merged = pd.merge_asof(
        left,
        statements.rename(columns={"ann_date": "date"}),
        on="date",
        by="code",
        direction="backward",
        allow_exact_matches=True,
    )
    merged.index = left.index

    derived = {}
    for name in fields:
        values = pd.Series(merged[name].to_numpy(dtype="float64"), index=left.index)
        derived[name] = values.reindex(ctx.panel.index)
    result = ctx
    for name, values in derived.items():
        result = result.with_field(name, values)
    return result


def attach_industry(ctx: Context, mapping: pd.DataFrame, column: str = "industry") -> Context:
    """挂行业分类。mapping: DataFrame[code, industry]（或用 code→industry 的 Series）。"""
    if isinstance(mapping, pd.Series):
        series = mapping
    else:
        series = mapping.set_index("code")[column]
    industry = ctx.panel["code"].astype(str).map(series)
    return ctx.with_field(column, industry)


def attach_index_returns(ctx: Context, benchmark: str | Path) -> Context:
    """把基准日收益广播到每个 (code, date) 行；交易日历不一致的行置缺失。"""
    index = pd.read_parquet(benchmark)
    index["date"] = pd.to_datetime(index["date"]).dt.normalize()
    level = index.sort_values("date").set_index("date")["close"]
    index_returns = level.pct_change()
    mapped = ctx.panel["date"].map(index_returns)
    return ctx.with_field("index_returns", mapped.astype("float64"))
