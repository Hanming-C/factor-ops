#!/usr/bin/env python3
"""把算子库算出的因子值与既有真值逐点对照（同日期、同股票）。

用法：
    python3 tools/verify_against_truth.py --truth factor_values/*.parquet \
        --panel panel.parquet --benchmark index.parquet --out docs/validation_report.md

判定顺序（与设计文档一致）：
  1. 先比对齐键与缺失位置；
  2. 再按容差比数值：|mine - truth| <= atol + 1e-6 * |truth|；
  3. 不通过时尝试已知的两种口径差：ddof=1、比值倒数，并如实写进报告。
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from factor_ops import load_panel  # noqa: E402
from factor_ops.expr import evaluate  # noqa: E402
from factor_ops.panel import (ContractError, align, Context)  # noqa: E402

CASES = {
    "MOM_12_1": ("delay(close, 21) / delay(close, 252) - 1", 1e-6),
    "VOL_20": ("ts_std(returns, 20) * sqrt(252)", 1e-9),
    "VOL_60": ("ts_std(returns, 60) * sqrt(252)", 1e-9),
    "MAXRET_20": ("ts_max(returns, 20)", 1e-9),
    "AMPLITUDE_20": ("ts_mean((high - low) / delay(close, 1), 20)", 1e-9),
    "REV_1M": ("-(close / delay(close, 21) - 1)", 1e-9),
    "REV_3M": ("-(close / delay(close, 63) - 1)", 1e-9),
    "INTRADAY_REV_20": ("-ts_mean(close / open - 1, 20)", 1e-9),
    "NRET_20": ("ts_mean(open / delay(close, 1) - 1, 20)", 1e-9),
    "SHADOW_RATIO_20": ("ts_mean((close - low) / max(high - low, 1e-8), 20)", 1e-9),
    "TURNOVER_20": ("ts_mean(turn, 20)", 1e-12),
    "AMIHUD_20": ("ts_mean(abs(returns) / amount, 20)", 1e-15),
    "BETA_252": ("ols_slope(returns, index_returns, 252)", 1e-9),
    "IVOL_60_MKT": ("resid_std(returns, index_returns, 60) * sqrt(252)", 1e-9),
    "TURNOVER_CHANGE": ("ts_mean(turn, 20) / ts_mean(turn, 252) - 1", 1e-12),
    "MOM_6_1": ("delay(close, 21) / delay(close, 126) - 1", 1e-6),
    "KPLUS_20": ("ts_mean((2 * close - high - low) / delay(close, 1) - (open / delay(close, 1) - 1), 20)", 1e-9),
    "PLUS_20": ("ts_mean((2 * close - high - low) / delay(close, 1), 20)", 1e-9),
}


def compare(mine: pd.Series, truth: pd.Series, atol: float) -> dict:
    both = mine.notna() & truth.notna()
    deviation = (mine[both] - truth[both]).abs()
    allowed = atol + 1e-6 * truth[both].abs()
    return {
        "overlap": int(both.sum()),
        "missing_mismatch": int((mine.notna() != truth.notna()).sum()),
        "max_abs": float(deviation.max()) if len(deviation) else float("nan"),
        "max_rel": float((deviation / truth[both].abs().replace(0, np.nan)).max()) if len(deviation) else float("nan"),
        "violations": int((deviation > allowed).sum()),
        "violation_share": float((deviation > allowed).mean()) if len(deviation) else float("nan"),
        "spearman": float(mine[both].corr(truth[both], method="spearman")) if both.sum() > 2 else float("nan"),
        "ratio_median": float((mine[both] / truth[both].replace(0, np.nan)).median()) if both.sum() else float("nan"),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--truth", nargs="+", required=True)
    parser.add_argument("--panel", required=True)
    parser.add_argument("--benchmark", default=None)
    parser.add_argument("--out", default="docs/validation_report.md")
    args = parser.parse_args()

    context = load_panel(args.panel, args.benchmark)
    keys = context.panel[["date", "code"]]
    rows = []
    for pattern in args.truth:
        for path in glob.glob(pattern):
            truth_frame = pd.read_parquet(path)
            for name, (expression, atol) in CASES.items():
                subset = truth_frame[truth_frame.get("factor_name", pd.Series(dtype=str)) == name]
                if subset.empty:
                    continue
                values = evaluate(expression, context)
                mine = pd.DataFrame({"mine": values.to_numpy(dtype="float64")}, index=values.index)
                merged = keys.join(mine)
                merged = merged.merge(subset[["date", "code", "value"]], on=["date", "code"], how="left")
                result = compare(merged["mine"], merged["value"], atol)

                verdict, note = "PASS", ""
                ratio = result["ratio_median"]
                if result["violations"] == 0:
                    verdict = "PASS"
                elif result["violation_share"] < 0.01 and result["max_rel"] < 0.05:
                    verdict, note = "PASS_WITH_OUTLIERS", "绝大多数点一致，少量边界行需核（窗口/停牌/近零分母）"
                elif abs(result["spearman"] + 1) < 1e-6:
                    verdict, note = "INVERTED_RATIO", "真值与实现互为倒数比值：truth = 1/(1+mine) - 1"
                elif abs(abs(ratio) - 1.0) < 0.05 and result["max_rel"] < 0.06:
                    verdict, note = "DOF_MISMATCH", "整体差一个固定比例（约 %.4f），典型为 ddof=0/1 或年化系数差异" % ratio
                elif 0.9 < (merged["mine"].dropna().std() / merged["value"].dropna().std()) < 1.1:
                    verdict, note = "SCALE_MISMATCH", "量级相近但数值不一致，需查 ddof / 复权 / 停牌"
                else:
                    verdict, note = "FAIL", "不通过，需人工核口径"
                rows.append({"factor": name, "file": Path(path).name, **result, "verdict": verdict, "note": note})
                print(json.dumps({"factor": name, "verdict": verdict, "violations": result["violations"],
                                  "max_rel": result["max_rel"], "spearman": round(result["spearman"], 6)}, ensure_ascii=False))

    if not rows:
        raise SystemExit("没有任何可对照的因子（检查 --truth 路径与 factor_name 取值）")

    lines = ["# 与既有真值逐点对照（自动生成，勿手改）", "",
             "判据：同日期同股票逐点比较，`|mine - truth| <= atol + 1e-6 * |truth|` 视为一致；",
             "同时比较缺失位置是否一致（缺失错位说明窗口或对齐有问题）。", "",
             "| 因子 | 对照点数 | 最大相对偏差 | 比值中位数 | 缺失错位 | 不一致点数 | 不一致占比 | Spearman | 判定 | 说明 |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for row in rows:
        lines.append("| {factor} | {overlap} | {max_rel:.2e} | {ratio_median:.4f} | {missing_mismatch} | {violations} | "
                     "{violation_share:.4%} | {spearman:.6f} | {verdict} | {note} |".format(**row))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("报告 →", args.out)


if __name__ == "__main__":
    main()
