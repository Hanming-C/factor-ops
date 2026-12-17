"""应计利润/平均资产（accruals）—— 目标验证器原生公式提交。

原始表达式：(np_ttm - cfo_ttm) / ((ta + ta_period_start) / 2)
目标公式：((NP_TTM - CFO_TTM) / ((TA + TA_PERIOD_START) / 2))
上游版本：64c063a7479ca3ad29c08a1b097baff8a2a1cca2
生成：factor-ops 1.2.0

compute(panel) 直接调用目标仓库的 formula_compiler.compile_formula，因此计算走的是
目标自己的算子库，没有第二套实现。字段口径见 spec.json 的 required_fields。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from research_core.factor_lab.formula_compiler import compile_formula

FACTOR_NAME = 'accruals'
NATIVE_FORMULA = '((NP_TTM - CFO_TTM) / ((TA + TA_PERIOD_START) / 2))'
REQUIRED_FIELDS = ['cfo_ttm', 'np_ttm', 'ta', 'ta_period_start']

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
