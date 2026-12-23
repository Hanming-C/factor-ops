"""WorldQuant Alpha#83（worldquant_alpha_83）—— 目标验证器原生公式提交。

原始表达式：((rank(delay(((high - low) / (ts_sum(close, 5) / 5)), 2)) * rank(rank(volume))) / (((high - low) / (ts_sum(close, 5) / 5)) / (vwap - close)))
目标公式：((RANK(((((HIGH - LOW) / (SUM(CLOSE, 5) / 5))) - DELTA(((HIGH - LOW) / (SUM(CLOSE, 5) / 5)), 2))) * RANK(RANK(VOLUME))) / (((HIGH - LOW) / (SUM(CLOSE, 5) / 5)) / (VWAP - CLOSE)))
上游版本：64c063a7479ca3ad29c08a1b097baff8a2a1cca2
生成：factor-ops 1.3.0

compute(panel) 直接调用目标仓库的 formula_compiler.compile_formula，因此计算走的是
目标自己的算子库，没有第二套实现。字段口径见 spec.json 的 required_fields。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from research_core.factor_lab.formula_compiler import compile_formula

FACTOR_NAME = 'worldquant_alpha_83'
NATIVE_FORMULA = '((RANK(((((HIGH - LOW) / (SUM(CLOSE, 5) / 5))) - DELTA(((HIGH - LOW) / (SUM(CLOSE, 5) / 5)), 2))) * RANK(RANK(VOLUME))) / (((HIGH - LOW) / (SUM(CLOSE, 5) / 5)) / (VWAP - CLOSE)))'
REQUIRED_FIELDS = ['close', 'high', 'low', 'volume', 'amount']

_ALPHA = None


def _alpha():
    global _ALPHA
    if _ALPHA is None:
        _ALPHA = compile_formula(NATIVE_FORMULA, alpha_name="_factor")
    return _ALPHA


def compute(panel):
    if not isinstance(panel, pd.DataFrame):
        raise TypeError("compute(panel) 需要长表面板 DataFrame")
    missing = [name for name in REQUIRED_FIELDS if name not in panel.columns]
    if missing:
        raise ValueError("输入面板缺列：" + ", ".join(missing))
    ordered = panel.sort_values(["code", "date"], kind="mergesort")
    values = _alpha()(ordered)
    return pd.Series(values, index=ordered.index).reindex(panel.index)
