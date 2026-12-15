"""字段契约：表达式里能出现的字段，以及它们的单位、时间轴和阻断条件。

一处定义，三处共用：数据适配层（data.py）、表达式校验（expr.py）、
需求扫描（tools/scan_dictionary.py）。字段口径要改，只改这里。
"""
from __future__ import annotations

FIELD_CONTRACT = {
    "close": {"unit": "元", "axis": "exchange_session", "basis": "复权（默认口径）", "blocked_if": "混用复权与原价、来源未声明"},
    "open": {"unit": "元", "axis": "exchange_session", "basis": "复权（默认口径）", "blocked_if": "混用复权与原价"},
    "high": {"unit": "元", "axis": "exchange_session", "basis": "复权（默认口径）", "blocked_if": "混用复权与原价"},
    "low": {"unit": "元", "axis": "exchange_session", "basis": "复权（默认口径）", "blocked_if": "混用复权与原价"},
    "volume": {"unit": "股", "axis": "exchange_session", "basis": "不复权", "blocked_if": "把手数当股数"},
    "amount": {"unit": "元", "axis": "exchange_session", "basis": "不复权", "blocked_if": "把手数当金额；非正值用于非流动性分母"},
    "returns": {"unit": "小数", "axis": "exchange_session", "basis": "由同一复权基准的收盘价派生", "blocked_if": "自动填充空价、跨股票取昨收"},
    "turn": {"unit": "小数", "axis": "exchange_session", "basis": "供应商换手率，股本口径需注明", "blocked_if": "单位不明；用成交量直接代替换手率"},
    "float_shares": {"unit": "股", "axis": "exchange_session", "basis": "当日已知流通股数", "blocked_if": "用总股本代替，或用最新股本回填历史"},
    "vwap": {"unit": "元", "axis": "exchange_session", "basis": "成交额 / 成交量", "blocked_if": "成交量单位不明"},
    "index_returns": {"unit": "小数", "axis": "exchange_session", "basis": "基准指数收盘价派生", "blocked_if": "基准与个股交易日历不一致"},
    "cap": {"unit": "元", "axis": "exchange_session", "basis": "总市值（未复权价 × 总股本）", "blocked_if": "股本口径不明"},
    "equity": {"unit": "元", "axis": "report_period", "basis": "归母净资产", "blocked_if": "用报告期代替公告日"},
    "ta": {"unit": "元", "axis": "report_period", "basis": "总资产", "blocked_if": "用报告期代替公告日"},
}

KNOWN_FIELDS = tuple(FIELD_CONTRACT)


def known(name: str) -> bool:
    return name in FIELD_CONTRACT
