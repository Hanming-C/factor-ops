#!/usr/bin/env python3
"""扫描因子字典，产出算子需求矩阵与覆盖率报告。

用法：
    python3 tools/scan_dictionary.py --dictionary dictionary.csv \
        [--calc-exprs calc_exprs.json] [--panel panel.parquet --benchmark index.parquet] \
        [--out-dir docs]

分类（互斥）：
    SUPPORTED          表达式可解析，函数、字段、窗口参数齐备
    EMPTY              没有计算表达式
    MODEL_OR_PROSE     不是单因子表达式（赋值、中文说明、模型调用）
    MISSING_OP         含未登记的算子
    UNKNOWN_FIELD      含未登记的字段
    UNBOUND_WINDOW     滚动算子的窗口不是常量（论文里的 n、无法绑定）
    FIELD_UNAVAILABLE  字段已登记但当前数据源没有
给了 --panel 时，SUPPORTED 会真的算一遍，记 RAN_OK / RUN_ERROR 与非空率。
"""
from __future__ import annotations

import argparse
import ast
import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from factor_ops.expr import FUNCTIONS, analyze, clean, evaluate, window_argument  # noqa: E402
from factor_ops.fields import KNOWN_FIELDS  # noqa: E402
from factor_ops.panel import ContractError  # noqa: E402


def _unbound_window(text: str) -> bool:
    try:
        tree = ast.parse(clean(text), mode="eval")
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        position = window_argument(getattr(node.func, "id", "") or "")
        if position < 0:
            continue
        if len(node.args) <= position or not isinstance(node.args[position], ast.Constant):
            return True
    return False


def classify(expression: str, available_fields: set[str]) -> tuple[str, str]:
    if not clean(expression):
        return "EMPTY", "字典未提供计算表达式"
    info = analyze(expression)
    if info.error and info.error.startswith("E_SYNTAX"):
        return "MODEL_OR_PROSE", "不是单因子表达式：" + info.error
    if info.error == "E_EMPTY":
        return "EMPTY", "空表达式"
    if info.unknown_functions:
        return "MISSING_OP", "未登记算子：" + ", ".join(info.unknown_functions)
    if info.unknown_fields:
        return "UNKNOWN_FIELD", "未登记字段：" + ", ".join(info.unknown_fields)
    if _unbound_window(expression):
        return "UNBOUND_WINDOW", "滚动窗口未绑定为常量"
    missing = [name for name in info.fields if available_fields and name not in available_fields]
    if missing:
        return "FIELD_UNAVAILABLE", "数据源缺字段：" + ", ".join(missing)
    return "SUPPORTED", "可解析、依赖齐备"


def load_expressions(dictionary: Path, calc_exprs: Path | None) -> tuple[dict, dict]:
    rows = {}
    with dictionary.open(encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            rows[row["factor_id"]] = row
    extra = {}
    if calc_exprs and calc_exprs.exists():
        extra = {k: v for k, v in json.loads(calc_exprs.read_text(encoding="utf-8")).items()
                 if not k.startswith("_")}
    return rows, extra


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dictionary", required=True)
    parser.add_argument("--calc-exprs", default=None)
    parser.add_argument("--panel", default=None)
    parser.add_argument("--benchmark", default=None)
    parser.add_argument("--out-dir", default="docs")
    args = parser.parse_args()

    rows, extra = load_expressions(Path(args.dictionary), Path(args.calc_exprs) if args.calc_exprs else None)

    available_fields: set[str] = set()
    context = None
    if args.panel:
        import pandas as pd
        from factor_ops.data import load_panel
        context = load_panel(args.panel, args.benchmark)
        frame = context.panel
        available_fields = {name for name in KNOWN_FIELDS if name in frame.columns}
        available_fields |= {"returns"}
        if "index_returns" in context._fields:
            available_fields.add("index_returns")

    records = []
    for factor_id, row in rows.items():
        expression = (row.get("calc_expr") or "").strip()
        status, reason = classify(expression, available_fields)
        nonnull_share, run_error = None, ""
        if status == "SUPPORTED" and context is not None:
            try:
                values = evaluate(expression, context)
                nonnull_share = float(values.notna().mean())
                status = "RAN_OK" if nonnull_share > 0 else "RAN_EMPTY"
            except (ContractError, ValueError) as error:
                status, run_error = "RUN_ERROR", str(error)[:120]
        info = analyze(expression)
        records.append({
            "factor_id": factor_id,
            "name_cn": row.get("name_cn", ""),
            "expression": expression,
            "status": status,
            "reason": run_error or reason,
            "functions": " ".join(info.functions),
            "fields": " ".join(info.fields),
            "nonnull_share": "" if nonnull_share is None else f"{nonnull_share:.4f}",
        })

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "requirements.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)

    counts: dict[str, int] = {}
    for record in records:
        counts[record["status"]] = counts.get(record["status"], 0) + 1
    total = len(records)

    operator_usage: dict[str, int] = {}
    for row in rows.values():
        for name in analyze((row.get("calc_expr") or "")).functions:
            operator_usage[name] = operator_usage.get(name, 0) + 1

    supported = [r for r in records if r["status"] in ("SUPPORTED", "RAN_OK", "RAN_EMPTY", "RUN_ERROR")]
    lines = [
        "# 覆盖率报告（自动生成，勿手改）",
        "",
        f"- 字典因子总数：**{total}**",
        f"- 首版可解析并跑通（RAN_OK）：**{counts.get('RAN_OK', 0)}**",
        f"- 静态可解析（SUPPORTED，未跑数）：**{counts.get('SUPPORTED', 0)}**",
        f"- 被阻断合计：**{total - counts.get('RAN_OK', 0) - counts.get('SUPPORTED', 0)}**",
        "",
        "## 状态分布",
        "",
        "| 状态 | 数量 | 含义 |",
        "|---|---|---|",
    ]
    meaning = {
        "RAN_OK": "已用真实面板算出非空值",
        "SUPPORTED": "可解析，但本次未提供面板",
        "EMPTY": "字典没有计算表达式",
        "MODEL_OR_PROSE": "不是单因子表达式（赋值、说明文字、模型调用）",
        "MISSING_OP": "含未登记算子",
        "UNKNOWN_FIELD": "含未登记字段",
        "UNBOUND_WINDOW": "滚动窗口不是常量",
        "FIELD_UNAVAILABLE": "字段已登记但数据源没有",
        "RAN_EMPTY": "算得出但全为缺失",
        "RUN_ERROR": "执行报错",
    }
    for status, count in sorted(counts.items(), key=lambda item: -item[1]):
        lines.append(f"| {status} | {count} | {meaning.get(status, '')} |")

    lines += ["", "## 算子使用面（字典全量，静态统计）", "", "| 算子 | 涉及表达式数 | 是否已发布 |", "|---|---|---|"]
    for name, count in sorted(operator_usage.items(), key=lambda item: -item[1]):
        lines.append(f"| {name} | {count} | {'是' if name in FUNCTIONS else '否'} |")

    lines += ["", "## 首版跑通的因子", "", "| 因子 | 表达式 | 非空率 |", "|---|---|---|"]
    for record in records:
        if record["status"] == "RAN_OK":
            lines.append(f"| {record['factor_id']} | `{record['expression']}` | {record['nonnull_share']} |")

    lines += ["", "## 被阻断的因子与原因", "", "| 因子 | 状态 | 原因 |", "|---|---|---|"]
    for record in records:
        if record["status"] not in ("RAN_OK", "SUPPORTED"):
            lines.append(f"| {record['factor_id']} | {record['status']} | {record['reason']} |")

    (out_dir / "coverage.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"total": total, "counts": counts, "csv": str(csv_path)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
