"""factor_ops —— A 股因子算子库（首版）。

用法：
    from factor_ops import load_panel, evaluate
    ctx = load_panel("panel.parquet", benchmark="index.parquet")
    values = evaluate("ts_std(returns, 20) * sqrt(252)", ctx)
"""
from . import codegen, cross_ops, dialects, data, expr, fields, group_ops, math_ops, panel, stats_ops, time_ops
from .data import attach_index_returns, attach_industry, attach_pit_financials, load_panel
from .expr import ExprError, analyze, evaluate
from .panel import Context, ContractError

__version__ = "0.8.1"

__all__ = [
    "Context",
    "ContractError",
    "ExprError",
    "analyze",
    "attach_index_returns",
    "attach_industry",
    "attach_pit_financials",
    "data",
    "evaluate",
    "codegen",
    "cross_ops",
    "dialects",
    "expr",
    "group_ops",
    "fields",
    "load_panel",
    "math_ops",
    "panel",
    "stats_ops",
    "time_ops",
]
