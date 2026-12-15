"""方言互译：我们的 DSL ↔ agentmatrix-research 验证器的 GTJA 公式方言。

两个用途：
  1. 交叉校验：把我们的表达式翻译成老师验证器的 formula_compiler 能吃的写法，
     用它独立算一遍，和我们的结果对拍（多一套实现做参照）；
  2. 提交适配：如果走 formula 通道，需要知道哪些算子他那边没有（见 GAPS）。

翻译规则（实测有效，见 docs/dialect_compatibility.md）：
  * 函数名变大写：ts_mean → MEAN、ts_std → STD、delay → DELAY、rank → RANK …
  * sqrt(x) → (x)^0.5（他侧无 SQRT，^ 是保号乘幂，对非负值等价）
  * 逐元素 max(a, b) → ((a) > (b)) * (a) + ((a) <= (b)) * (b)（他侧 IF 只在顶层生效）
  * 字段大小写不敏感；额外字段（turn / index_returns）要经 field_map 显式映射
"""
from __future__ import annotations

import re

from .expr import analyze

# 我们的小写函数 → 他的大写函数
FUNCTION_MAP = {
    "ts_mean": "MEAN", "ts_std": "STD", "stddev": "STD", "ts_max": "MAX", "ts_min": "MIN",
    "ts_sum": "SUM", "ts_rank": "TS_RANK", "delta": "DELTA", "delay": "DELAY",
    "rank": "RANK", "correlation": "CORR", "ols_slope": "REGBETA",
    "abs": "ABS", "log": "LOG", "sign": "SIGN", "neutralize": "INDNEUTRALIZE",
}

# 他方言**没有**的算子（要么改写，要么他那边补）
GAPS = {
    "ols_resid": "无残差序列算子（只有 REGBETA 斜率）",
    "resid_std": "无窗内残差标准差",
    "ts_median": "无滚动中位数",
    "avg": "无期初期末均值",
    "ts_count": "无窗口计数",
    "zscore": "无截面标准化（SCALE 语义不同）",
    "winsorize": "无去极值",
    "industry_mean": "无行业均值（INDNEUTRALIZE 只做去均值）",
    "industry_median": "无行业中位数",
    "group_rank": "无组内排名",
}

# 他方言里已实现但**没注册**的函数（在 formula_compiler._PANEL_OPERATORS 补一行即可）
NEEDS_REGISTRATION = {
    "DELAY": 'fc._PANEL_OPERATORS["DELAY"] = ("ts_delay", 1)',
    "SQRT": '_SERIES_OPERATORS["SQRT"] = "np.sqrt"',
}

FIELD_MAP = {
    "OPEN": "open", "HIGH": "high", "LOW": "low", "CLOSE": "close", "VOLUME": "volume",
    "AMOUNT": "amount", "VWAP": "vwap", "RETURNS": "returns",
    "TURN": "turn", "INDEX_RETURNS": "index_returns",
}


def to_gtja(expr: str) -> tuple[str | None, str]:
    """返回 (译式, 不可译原因)。不可译时译式为 None。"""
    info = analyze(expr)
    blocked = sorted({name for name in info.functions + info.unknown_functions if name in GAPS})
    if blocked:
        return None, "；".join(f"{name}: {GAPS[name]}" for name in blocked)

    text = expr
    text = re.sub(r"\bsqrt\(([^()]*)\)", r"((\1)^0.5)", text)
    text = re.sub(r"\bmax\(([^,()]+),\s*([^()]+)\)",
                  r"(((\1) > (\2)) * (\1) + ((\1) <= (\2)) * (\2))", text)
    text = re.sub(r"\bmin\(([^,()]+),\s*([^()]+)\)",
                  r"(((\1) < (\2)) * (\1) + ((\1) >= (\2)) * (\2))", text)
    for ours, theirs in FUNCTION_MAP.items():
        text = re.sub(rf"\b{ours}\(", theirs + "(", text)
    return text, ""


def unsupported(expr: str) -> list[str]:
    """列出该表达式里他方言缺失的算子。"""
    info = analyze(expr)
    return sorted({name for name in info.functions + info.unknown_functions if name in GAPS})
