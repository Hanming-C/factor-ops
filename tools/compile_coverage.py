"""把整本因子字典跑一遍编译，看有多少条真的拿到了机器表达式、卡在哪一步。

    python3 tools/compile_coverage.py [--dictionary PATH] [--json OUT]

只说机械事实：拿到表达式 / 编译状态分布 / 卡住的原因归类。
字典里 calc_expr 为空的行会走 formula_expr 转写（含平台指标展开），这是本轮新增的能力。
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from factor_ops.target_agentmatrix import compile_record  # noqa: E402

DEFAULT = Path.home() / "Desktop/quant_research/site/factor-db/data/dictionary.csv"


def reason_bucket(result) -> str:
    """把阻断原因归成「下一步该做什么」，不重复状态名。"""
    if result.compiled:
        return "已编译"
    reason = result.reason or ""
    missing = getattr(result, "missing_ops", None) or []
    if missing:
        return "缺算子：" + "、".join(missing[:3])
    if "缺字段" in reason or "字段" in reason:
        return "缺数据列"
    if "待显式化" in reason:
        return "记法待显式化"
    if "窗口" in reason or "参数" in reason:
        return "窗口/参数待确认"
    if "没有公式" in reason or "空" in reason:
        return "字典没有公式"
    return re.sub(r"[：:].*", "", reason)[:30] or "其它"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dictionary", type=Path, default=DEFAULT)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    rows = list(csv.DictReader(args.dictionary.open(encoding="utf-8")))
    with ThreadPoolExecutor(args.workers) as pool:
        results = list(pool.map(compile_record, rows))
    status = collections.Counter(result.status for result in results)
    buckets = collections.Counter(reason_bucket(result) for result in results)
    expressed = [result for result in results if (result.expression or "").strip()]
    from_calc = sum(1 for row in rows if (row.get("calc_expr") or "").strip())
    from_formula = sum(1 for row, result in zip(rows, results)
                       if not (row.get("calc_expr") or "").strip()
                       and (row.get("formula_expr") or "").strip()
                       and (result.expression or "").strip())
    report = {
        "dictionary": str(args.dictionary),
        "records": len(rows),
        "with_calc_expr": from_calc,
        "expressions_after_compile": len(expressed),
        "from_formula_expr": from_formula,
        "status": dict(sorted(status.items(), key=lambda kv: -kv[1])),
        "buckets": dict(sorted(buckets.items(), key=lambda kv: -kv[1])),
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(text + "\n", encoding="utf-8")
    print(f"记录 {report['records']}｜原有 calc_expr {report['with_calc_expr']}｜"
          f"编译后拿到表达式 {report['expressions_after_compile']}（其中 {from_formula} 条来自 formula_expr 转写）")
    for key, value in report["status"].items():
        print(f"  {key:24s}{value:5d}")
    print("卡点归类：")
    for key, value in report["buckets"].items():
        print(f"  {key:28s}{value:5d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
