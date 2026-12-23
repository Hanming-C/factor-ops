#!/usr/bin/env python3
"""扩展算子逐点比对：目标端实现 vs 本库引擎，在同一块面板上比。

这是补丁能站住的唯一理由——不是"风格一致"，是**数值一致**。

    python3 tools/operator_parity.py                       # 对当前 FACTOR_OPS_UPSTREAM 所指的上游
    FACTOR_OPS_UPSTREAM=/tmp/patched python3 tools/operator_parity.py
    python3 tools/operator_parity.py --json                 # 机器可读

退出码：任一条不一致即 1（缺算子算 skip，不算失败）。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from factor_ops import upstream  # noqa: E402
from factor_ops.expr import evaluate  # noqa: E402
from factor_ops.native_verify import with_engine_aliases  # noqa: E402
from factor_ops.panel import Context  # noqa: E402

#: (目标公式, 本库表达式, 说明)。字段名一律用已登记口径。
CASES: list[tuple[str, str, str]] = [
    ("ZSCORE(CLOSE)", "zscore(close)", "截面标准化"),
    ("WINSORIZE(CLOSE)", "winsorize(close)", "截面分位去极值"),
    ("TS_MEDIAN(CLOSE, 10)", "ts_median(close, 10)", "滚动中位数"),
    ("TS_PRODUCT(CLOSE, 5)", "ts_product(close, 5)", "滚动连乘"),
    ("COV(CLOSE, OPEN, 10)", "covariance(close, open, 10)", "滚动样本协方差"),
    ("DECAY_LINEAR(CLOSE, 5)", "decay_linear(close, 5)", "线性衰减"),
    ("SCALE(CLOSE, 1)", "scale(close)", "截面缩放"),
    ("TS_COUNT(CLOSE, 10)", "ts_count(close, 10)", "窗口非缺失计数"),
    ("MAX2(CLOSE, OPEN)", "max(close, open)", "逐元素取大"),
    ("MIN2(CLOSE, OPEN)", "min(close, open)", "逐元素取小"),
    ("GROUP_MEAN(CLOSE, INDUSTRY)", "industry_mean(close, industry)", "组内均值"),
    ("GROUP_MEDIAN(CLOSE, INDUSTRY)", "industry_median(close, industry)", "组内中位数"),
    ("GROUP_RANK(CLOSE, INDUSTRY)", "group_rank(close, industry)", "组内百分位"),
    ("REGRESID(CLOSE, OPEN, 20)", "ols_resid(close, open, 20)", "单因子回归当日残差"),
    ("RESIDUAL_STD(CLOSE, OPEN, 20)", "resid_std(close, open, 20)", "窗口残差标准差"),
    ("VECTOR_STD(EPS_EST)", "vector_std(eps_est)", "向量总体标准差"),
    ("VECTOR_MEAN(EPS_EST)", "vector_mean(eps_est)", "向量均值"),
    ("VECMEDIAN25(PEER_CASH_PROFIT_25)", "peer_median25(peer_cash_profit_25)", "25 家同行中位数"),
    ("MULTIRESID(CLOSE, EPS_EST, 5)", "multi_resid(close, eps_est, 5)", "多因子回归当日残差"),
]


def panel() -> pd.DataFrame:
    """目标 demo 面板 + 分组列 + 向量列（口径与目标 CI 的面板一致）。"""
    frame = upstream.demo_panel().copy()
    frame["industry"] = np.where(frame["code"].str.endswith(("1", "2", "3", "4")), "I1", "I2")
    # 向量列必须让设计矩阵满秩，否则两端口径都只能给缺失（退化输入不算比对）
    frame["eps_est"] = [[float((row * (j + 2)) % 19) for j in range(3)] for row in range(len(frame))]
    frame["peer_cash_profit_25"] = [[float(row % 7 + j) for j in range(25)] for row in range(len(frame))]
    return frame


def compare(formula: str, expression: str) -> dict:
    frame = panel()
    try:
        target = upstream.compile_formula(formula, alpha_name="_parity")(frame)
    except Exception as exc:  # 补丁没打上 / 名字不存在
        return {"status": "missing", "reason": f"{type(exc).__name__}: {exc}"}
    local = pd.Series(evaluate(expression, Context(with_engine_aliases(frame))), index=frame.index)
    target = pd.Series(target, index=frame.index, dtype=float)

    mask_target = target.notna().to_numpy()
    mask_local = local.notna().to_numpy()
    mask_mismatch = int((mask_target != mask_local).sum())
    both = mask_target & mask_local
    if not both.any():
        return {"status": "failed", "reason": "没有共同有效点", "mask_mismatch": mask_mismatch}
    a = target.to_numpy(dtype=float)[both]
    b = local.to_numpy(dtype=float)[both]
    scale = np.maximum(np.abs(a), np.abs(b))
    relative = np.where(scale > 0, np.abs(a - b) / np.where(scale > 0, scale, 1), np.abs(a - b))
    ok = mask_mismatch == 0 and bool(np.all(relative <= 1e-8 + 1e-12))
    return {
        "status": "passed" if ok else "failed",
        "points": int(both.sum()),
        "mask_mismatch": mask_mismatch,
        "max_rel_diff": float(relative.max()),
        "reason": "" if ok else "数值或有效点位置不一致",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    results = []
    for formula, expression, label in CASES:
        outcome = compare(formula, expression)
        results.append({"formula": formula, "expression": expression, "label": label, **outcome})
    summary = {
        "upstream": upstream.locate().name,
        "commit": upstream.commit()[:12],
        "passed": sum(1 for item in results if item["status"] == "passed"),
        "failed": sum(1 for item in results if item["status"] == "failed"),
        "missing": sum(1 for item in results if item["status"] == "missing"),
        "results": results,
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        for item in results:
            mark = {"passed": "通过", "failed": "不一致", "missing": "目标端没有"}[item["status"]]
            if item["status"] == "passed":
                extra = f"（{item.get('points', 0):,} 点，差 {item.get('max_rel_diff')}）"
            else:
                extra = item.get("reason", "")
            print(f"{mark:6s} {item['label']:16s} {item['formula']:34s} {extra}")
        print(f"合计：通过 {summary['passed']} / 不一致 {summary['failed']} / 目标端缺 {summary['missing']}")
    if summary["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
