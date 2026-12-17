"""综合量价因子（16个高频量价合成）（factor_16）—— 目标验证器原生公式提交。

原始表达式：w_1 * f_1 + w_2 * f_2 + w_3 * f_3 + w_4 * f_4 + w_5 * f_5 + w_6 * f_6 + w_7 * f_7 + w_8 * f_8 + w_9 * f_9 + w_10 * f_10 + w_11 * f_11 + w_12 * f_12 + w_13 * f_13 + w_14 * f_14 + w_15 * f_15 + w_16 * f_16
目标公式：((((((((((((((((W_1 * F_1) + (W_2 * F_2)) + (W_3 * F_3)) + (W_4 * F_4)) + (W_5 * F_5)) + (W_6 * F_6)) + (W_7 * F_7)) + (W_8 * F_8)) + (W_9 * F_9)) + (W_10 * F_10)) + (W_11 * F_11)) + (W_12 * F_12)) + (W_13 * F_13)) + (W_14 * F_14)) + (W_15 * F_15)) + (W_16 * F_16))
上游版本：64c063a7479ca3ad29c08a1b097baff8a2a1cca2
生成：factor-ops 1.3.0

compute(panel) 直接调用目标仓库的 formula_compiler.compile_formula，因此计算走的是
目标自己的算子库，没有第二套实现。字段口径见 spec.json 的 required_fields。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from research_core.factor_lab.formula_compiler import compile_formula

FACTOR_NAME = 'factor_16'
NATIVE_FORMULA = '((((((((((((((((W_1 * F_1) + (W_2 * F_2)) + (W_3 * F_3)) + (W_4 * F_4)) + (W_5 * F_5)) + (W_6 * F_6)) + (W_7 * F_7)) + (W_8 * F_8)) + (W_9 * F_9)) + (W_10 * F_10)) + (W_11 * F_11)) + (W_12 * F_12)) + (W_13 * F_13)) + (W_14 * F_14)) + (W_15 * F_15)) + (W_16 * F_16))'
REQUIRED_FIELDS = ['f_1', 'f_10', 'f_11', 'f_12', 'f_13', 'f_14', 'f_15', 'f_16', 'f_2', 'f_3', 'f_4', 'f_5', 'f_6', 'f_7', 'f_8', 'f_9', 'w_1', 'w_10', 'w_11', 'w_12', 'w_13', 'w_14', 'w_15', 'w_16', 'w_2', 'w_3', 'w_4', 'w_5', 'w_6', 'w_7', 'w_8', 'w_9']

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
