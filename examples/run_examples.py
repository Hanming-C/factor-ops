#!/usr/bin/env python3
"""一条命令跑通：读面板 → 算 5 条真实表达式 → 打印非空率与样例值。

用法：
    python3 examples/run_examples.py --panel panel.parquet [--benchmark index.parquet]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from factor_ops import ExprError, evaluate, load_panel  # noqa: E402

EXAMPLES = {
    "VOL_20": "ts_std(returns, 20) * sqrt(252)",
    "MOM_12_1": "delay(close, 21) / delay(close, 252) - 1",
    "AMIHUD_20": "ts_mean(abs(returns) / amount, 20)",
    "AMPLITUDE_20": "ts_mean((high - low) / delay(close, 1), 20)",
    "SIZE_FLOAT(应报缺字段)": "log(float_shares * close)",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--panel", required=True)
    parser.add_argument("--benchmark", default=None)
    args = parser.parse_args()

    context = load_panel(args.panel, args.benchmark)
    print(f"面板 {len(context.panel):,} 行 · {context.panel['code'].nunique()} 只 · "
          f"{context.panel['date'].min():%Y-%m-%d}..{context.panel['date'].max():%Y-%m-%d}")
    for name, expression in EXAMPLES.items():
        try:
            values = evaluate(expression, context)
        except ExprError as error:
            print(f"{name:24} {error.code}: {error.message}")
            continue
        print(f"{name:24} 非空 {values.notna().mean():.4f} · 中位数 {values.median():.6g} · {expression}")


if __name__ == "__main__":
    main()
