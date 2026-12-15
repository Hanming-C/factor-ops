#!/usr/bin/env python3
"""把一条 factor-ops 表达式编译成 agentmatrix-research 能直接跑的提交目录。

产物（对齐 submissions/README.md 的三文件契约）：
    <out>/<factor_name>/factor.py        自包含 compute(panel)，只依赖 numpy/pandas
    <out>/<factor_name>/spec.json        因子规格（formula 写我们的表达式，注明来源）
    <out>/<factor_name>/test_factor.py   契约测试（索引对齐 / 预热 NaN / 空面板 / 缺列）

用法：
    python3 tools/emit_submission.py --name vol_20 --expression "ts_std(returns, 20) * sqrt(252)" \
        --display "20日实现波动率" --out submissions
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import factor_ops  # noqa: E402
from factor_ops.codegen import RUNTIME, generate, to_python  # noqa: E402
from factor_ops.expr import analyze  # noqa: E402

TEST_TEMPLATE = '''"""{display}（{name}）提交契约测试。

只验证契约与稳定性质（不替代因子数值测试）：
  1. 输出长度与索引严格对齐输入面板；
  2. 输入乱序后结果按索引一致（不按位置错配）；
  3. 预热期（不足窗口）为缺失；
  4. 空面板不崩、缺列抛明确异常。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factor import compute


def _panel(periods: int = 90, codes=("000001.XSHE", "000002.XSHE")) -> pd.DataFrame:
    rng = np.random.default_rng(7)
    dates = pd.bdate_range("2021-01-04", periods=periods)
    records = []
    for position, code in enumerate(codes):
        previous = 10.0 + 3.0 * position
        for date in dates:
            close = max(previous * (1.0 + rng.normal(0.0004, 0.02)), 1.0)
            records.append({
                "date": date, "code": code,
                "open": previous * (1.0 + rng.normal(0.0, 0.006)),
                "high": max(previous, close) * (1.0 + abs(rng.normal(0.0, 0.01))),
                "low": min(previous, close) * (1.0 - abs(rng.normal(0.0, 0.01))),
                "close": close,
                "volume": float(rng.integers(500_000, 5_000_000)),
                "amount": float(rng.integers(5_000_000, 50_000_000)),
                "turnover_rate": float(abs(rng.normal(0.012, 0.004))),
                "index_returns": float(rng.normal(0.0003, 0.01)),
                "circulation_a": 8.0e8 + 1.0e8 * position,
            })
            previous = close
    return pd.DataFrame(records)


class Test{cls}(unittest.TestCase):
    def test_index_alignment(self):
        panel = _panel()
        result = compute(panel)
        self.assertEqual(len(result), len(panel))
        self.assertTrue(result.index.equals(panel.index))

    def test_shuffled_input_gives_same_values(self):
        panel = _panel()
        shuffled = panel.sample(frac=1.0, random_state=11)
        straight = compute(panel)
        mixed = compute(shuffled)
        self.assertListEqual(list(mixed.index), list(shuffled.index))
        np.testing.assert_allclose(
            mixed.sort_index().to_numpy(), straight.sort_index().to_numpy(),
            rtol=1e-9, atol=1e-12, equal_nan=True,
        )

    def test_warmup_is_missing(self):
        panel = _panel(periods=5)
        result = compute(panel)
        self.assertTrue(result.isna().any(), "短面板应产生缺失而不是硬凑数值")

    def test_empty_panel(self):
        panel = _panel(periods=1).iloc[0:0]
        self.assertEqual(len(compute(panel)), 0)

    def test_missing_field_raises(self):
        panel = _panel(periods=5).drop(columns=["{drop_field}"])
        with self.assertRaises((KeyError, ValueError)):
            compute(panel)


if __name__ == "__main__":
    unittest.main()
'''


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--expression", required=True)
    parser.add_argument("--display", default="")
    parser.add_argument("--source", default="")
    parser.add_argument("--description", default="")
    parser.add_argument("--library", default="custom")
    parser.add_argument("--out", default="submissions")
    args = parser.parse_args()

    generated = generate(args.expression)
    info = analyze(args.expression)
    directory = Path(args.out) / args.name
    directory.mkdir(parents=True, exist_ok=True)

    doc = [
        f'"""{args.display or args.name}（{args.name}）',
        "",
        f"表达式：{args.expression}",
        "",
        "本文件由 factor-ops codegen 生成：语义与 factor_ops.expr.evaluate 逐点一致，",
        "只依赖 numpy / pandas，可直接被 submissions CI 执行。口径要点：",
        "  * 按 code 分组、按 date 升序，禁止跨股票混窗；",
        "  * 滚动窗口满窗口才出值，不足或窗内有缺失一律 NaN；",
        "  * 输出与输入面板索引严格对齐。",
        '"""',
    ]
    body = to_python(args.expression)
    (directory / "factor.py").write_text("\n".join(doc) + "\n" + RUNTIME + "\n\n" + body + "\n", encoding="utf-8")

    spec = {
        "factor_name": args.name,
        "library": args.library,
        "version": "1.0.0",
        "display_name": args.display or args.name,
        "source_document": args.source or "因子字典（自有 A股中低频因子库）",
        "formula": args.expression,
        "description": args.description or args.display or "",
        "frequency": "day",
        "sample_scope": "A 股（本库复现样本：沪深300 成分股）",
        "required_fields": [*generated.fields, *generated.groups],
        "parameters": {},
        "preprocessing": ["复权收盘价（入参需已复权）", "停牌按缺失处理", "不足满窗口不填充"],
        "neutralization": [],
        "tags": sorted(set(info.functions)),
        "notes": [f"原始表达式：{args.expression}", f"代码由 factor-ops {factor_ops.__version__} codegen 生成"],
        "metadata": {"origin_library": "factor-ops", "generator_version": factor_ops.__version__,
                     "expression": args.expression},
    }
    (directory / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    cls = "".join(part.capitalize() for part in args.name.split("_"))
    # 缺列测试要删的是「测试面板里真实存在的底层列」
    drop_alias = {"returns": "close", "vwap": "amount", "turn": "turnover_rate"}
    drop_field = drop_alias.get(generated.fields[0], generated.fields[0]) if generated.fields else "close"
    test_source = (TEST_TEMPLATE.replace("{display}", args.display or args.name)
                   .replace("{name}", args.name).replace("{cls}", cls)
                   .replace("{drop_field}", drop_field))
    (directory / "test_factor.py").write_text(test_source, encoding="utf-8")
    print(json.dumps({"dir": str(directory), "fields": spec["required_fields"],
                      "functions": info.functions}, ensure_ascii=False))


if __name__ == "__main__":
    main()
