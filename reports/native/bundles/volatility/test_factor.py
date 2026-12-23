"""波动率因子（VOLATILITY）（volatility）原生公式回归测试。

由 factor-ops 生成。黄金值是生成时用**目标编译器和目标算子库**在确定性面板上
算出的结果，容差 1e-9 相对量级；换上游版本后重跑必须一致，否则说明口径变了。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factor import NATIVE_FORMULA, REQUIRED_FIELDS, compute

CODES = ["stock_001", "stock_002", "stock_003", "stock_004"]
DATES = pd.bdate_range("2021-01-01", periods=65)
#: None 表示目标 demo 面板没有该因子的输入列，黄金值留待真实面板生成
GOLDEN = [None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, 0.0023628675171669155, 0.0023295886732446133, 0.0023015050015646943, 0.0022907776625940915, 0.002302107629926879, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, 0.002290777662594095, 0.0023021076299268844, 0.0023304573157862433, 0.002363538059176401, 0.00238743010624845, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, 0.00236353805917639, 0.0023874301062484417, 0.0023922900086237407, 0.0023760433956446954, 0.002345254638743409, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, 0.0023760433956447006, 0.002345254638743413, 0.002312904879918764, 0.002293247036592909, 0.0022952618163487194]


def _panel() -> pd.DataFrame:
    rows = []
    for index, code in enumerate(CODES):
        base = 10.0 + 3.0 * index
        for step, date in enumerate(DATES):
            close = base * (1 + 0.01 * np.sin(step / 3 + index))
            volume = 1_000_000 + 10_000 * step + 50_000 * index
            rows.append({
                "date": date, "code": code,
                "open": close * 1.001, "high": close * 1.01, "low": close * 0.99,
                "close": close, "volume": volume, "amount": volume * close,
                "float_shares": 8.0e8, "turnover_rate": volume / 8.0e8,
            })
    panel = pd.DataFrame(rows)
    ordered = panel.sort_values(["code", "date"], kind="mergesort")
    panel["returns"] = ordered.groupby("code", sort=False)["close"].pct_change().reindex(panel.index)
    panel["vwap"] = panel["amount"] / panel["volume"]
    index_close = panel.groupby("date")["close"].mean().sort_index()
    panel["index_returns"] = panel["date"].map(index_close.pct_change())
    return panel


class TestNativeFactor(unittest.TestCase):
    def test_formula_is_plain_gtja(self):
        self.assertIsInstance(NATIVE_FORMULA, str)
        self.assertTrue(NATIVE_FORMULA.strip())

    @unittest.skipUnless(GOLDEN, "目标 demo 面板没有该因子的输入列，需真实面板")
    def test_compute_covers_panel(self):
        panel = _panel()
        values = compute(panel)
        self.assertEqual(len(values), len(panel))
        self.assertGreater(int(values.notna().sum()), 0)

    def test_missing_column_fails_loudly(self):
        panel = _panel()
        available = [name for name in REQUIRED_FIELDS if name in panel.columns]
        if available:
            panel = panel.drop(columns=available)
        with self.assertRaises(ValueError):
            compute(panel)

    @unittest.skipUnless(GOLDEN, "目标 demo 面板没有该因子的输入列，需真实面板")
    def test_matches_pinned_golden(self):
        values = compute(_panel()).to_numpy(dtype=float)
        expected = np.array(GOLDEN, dtype=float)
        np.testing.assert_allclose(values, expected, rtol=1e-9, atol=1e-12, equal_nan=True)


if __name__ == "__main__":
    unittest.main()
