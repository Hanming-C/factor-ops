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


#: 状态 → （对外分类名，处置）
PLAN = {
    "COMPILED": ("已编译", "可直接生成提交目录"),
    "COMPILED_DEMO_BLOCKED": ("已编译（demo 面板缺列）", "表达式可用；提交时由对方补列"),
    "BLOCKED_PROSE": ("非公式：方法描述", "原文是自然语言/建模流程，等研究侧给写法或落成字段"),
    "BLOCKED_FIELD": ("缺字段", "要么接入数据，要么在字典里改用已有字段（逐条建议见清单）"),
    "BLOCKED_DATA": ("测试参考值生成失败", "表达式能读；合成测试没出有效点或含无穷，属工程待修"),
    "BLOCKED_SYNTAX": ("写法待修", "转录截断或用了不支持的结构，需回原文补全"),
    "BLOCKED_OP": ("缺算子（模型类为主）", "模型类离线落成字段；其余按清单确认"),
    "BLOCKED_WINDOW": ("窗口/参数待确认", "需拍板取整与映射规则（见窗口清单）"),
    "BLOCKED_MODEL": ("模型/记法待显式化", "需要研究侧给出显式写法"),
    "BLOCKED_EMPTY": ("没有公式", "字典里本来就没有公式"),
}


def classify_report(report: dict, rows: list[dict], results: list) -> str:
    """把全量状态汇成一张「分类 → 条数 → 处置」的表，并逐条列出待办。"""
    counts = collections.Counter(result.status for result in results)
    lines = ["# 因子编译卡点分类（自动生成）", "",
             f"字典：`{report['dictionary']}`，共 {report['records']} 条；"
             f"拿到机器表达式 {report['expressions_after_compile']} 条"
             f"（其中 {report['from_formula_expr']} 条来自公式列转写）。", "",
             "| 分类 | 条数 | 处置 |", "|---|---:|---|"]
    for status, count in counts.most_common():
        title, plan = PLAN.get(status, (status, "见清单"))
        lines.append(f"| {title} | {count} | {plan} |")
    groups = collections.defaultdict(list)
    for row, result in zip(rows, results):
        title = PLAN.get(result.status, (result.status, ""))[0]
        groups[title].append((row, result))
    for title, items in groups.items():
        if title.startswith("已编译"):
            continue
        lines += ["", f"## {title}（{len(items)} 条）", "",
                  "| 因子 | 中文名 | 原文公式（截断） | 卡点 |", "|---|---|---|---|"]
        for row, result in items:
            formula = (row.get("formula_expr") or "").replace("|", "/")[:80]
            reason = (result.reason or "").replace("|", "/")[:60]
            lines.append(f"| `{row.get('factor_id','')}` | {row.get('name_cn','')} | `{formula}` | {reason} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dictionary", type=Path, default=DEFAULT)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--report", type=Path)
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
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(classify_report(report, rows, results), encoding="utf-8")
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
