#!/usr/bin/env python3
"""翻译审计：哪些公式在翻译时做过假设、哪些可能被改了意思。

    python3 tools/translation_audit.py [--dictionary PATH] [--json OUT] [--csv OUT] [--report OUT]

判据来自**翻译器自己的改动记录**（`library_input.translate()` 逐步申报：哪条规则、动了哪个数字、
加了/去掉哪个算子），不再由审计器反推。这样「设计内的改写」与「真错译」才分得开：

  1. 结构等价（自动通过）：符号与前缀归一、期间换算、字段归一、四则函数还原、指标展开、别名归一。
  2. 需复核（语义类假设）：三元、逻辑、百分号、Rank 窗口、模糊窗口取整、中文写法。
  3. 疑似错译：算子账 / 数字账扣除已申报改动后**仍有差异**——有改动没被申报。
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from factor_ops.library_input import STEP_LABELS, calls, numbers, translate  # noqa: E402
from factor_ops.target_agentmatrix import compile_record  # noqa: E402

DEFAULT = Path.home() / "Desktop/quant_research/site/factor-db/data/dictionary.csv"

#: 需要人看一眼的语义类假设（其余步骤都是结构等价、有测试锁着）
SEMANTIC = {
    "ternary": "三元 a?b:c → if_else：操作数边界与右结合要对着原文核",
    "logical": "|| / && → max / min：假定两侧是 0/1 判定值",
    "percent": "百分号 n% → (n/100)：假定作者要的是小数口径",
    "rank_window": "Rank 第二参数：1 当截面、≥2 当时序（依据国泰君安表 6 与 Qlib）",
    "window_round": "模糊小数窗口取整：WorldQuant 公开公式的扰动量",
    "chinese": "中文写法：字段名映射与尾部从句截断",
}


def audit_row(row: dict) -> dict | None:
    original = (row.get("calc_expr") or "").strip() or (row.get("formula_expr") or "").strip()
    if not original:
        return None
    result = compile_record(row)
    if not result.status.startswith("COMPILED"):
        return None
    translation = translate(original)
    steps = translation.steps
    rules = [step["rule"] for step in steps]

    # 扣除已申报的改动，看还剩什么没解释
    declared_numbers = {value for step in steps for value in step["numbers"] + step["numbers_added"]}
    declared_calls = {value for step in steps for value in step["calls_added"] + step["calls_removed"]}
    lost_numbers = sorted(set(numbers(original)) - set(numbers(translation.text)) - declared_numbers)
    extra_numbers = sorted(set(numbers(translation.text)) - set(numbers(original)) - declared_numbers)
    lost_calls = sorted(set(calls(original)) - set(calls(translation.text)) - declared_calls)
    extra_calls = sorted(set(calls(translation.text)) - set(calls(original)) - declared_calls)
    residual = bool(lost_numbers or extra_numbers or lost_calls or extra_calls)

    semantic = [rule for rule in rules if rule in SEMANTIC]
    verdict = "疑似错译" if residual else ("需复核" if semantic else ("结构等价" if steps else "无改动"))
    return {
        "factor_id": row.get("factor_id", ""),
        "name_cn": row.get("name_cn", ""),
        "status": result.status,
        "verdict": verdict,
        "semantic": semantic,
        "steps": [{"rule": step["rule"], "label": STEP_LABELS.get(step["rule"], step["rule"]),
                   "numbers": step["numbers"], "numbers_added": step["numbers_added"],
                   "calls_added": step["calls_added"], "calls_removed": step["calls_removed"]}
                  for step in steps],
        "residual": {"lost_numbers": lost_numbers, "extra_numbers": extra_numbers,
                     "lost_calls": lost_calls, "extra_calls": extra_calls},
        "original": original[:220],
        "translated": (translation.text or "")[:220],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dictionary", type=Path, default=DEFAULT)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    rows = list(csv.DictReader(args.dictionary.open(encoding="utf-8")))
    items = [item for item in (audit_row(row) for row in rows) if item]
    verdicts = collections.Counter(item["verdict"] for item in items)
    rules = collections.Counter(rule for item in items for rule in item["semantic"])
    all_rules = collections.Counter(step["rule"] for item in items for step in item["steps"])
    report = {"dictionary": str(args.dictionary), "records": len(rows), "audited": len(items),
              "verdicts": dict(verdicts), "semantic_rules": dict(rules.most_common()),
              "all_rules": dict(all_rules.most_common()), "items": items}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["因子ID", "中文名", "结论", "需复核的语义规则", "全部步骤", "残留差异", "原文", "翻译后"])
            for item in items:
                residual = "; ".join(f"{key}={value}" for key, value in item["residual"].items() if value)
                writer.writerow([item["factor_id"], item["name_cn"], item["verdict"],
                                 "、".join(SEMANTIC.get(rule, rule) for rule in item["semantic"]),
                                 "、".join(step["label"] for step in item["steps"]),
                                 residual, item["original"], item["translated"]])
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(markdown(report), encoding="utf-8")
    print("审计", report["audited"], "条｜", report["verdicts"], "｜语义规则", report["semantic_rules"])
    return 0


def markdown(report: dict) -> str:
    lines = ["# 翻译审计：改动记录与错译风险（自动生成）", "",
             f"字典 `{report['dictionary']}`，共 {report['records']} 条；审计对象为**编译通过**的 "
             f"{report['audited']} 条。", "",
             "判据来自翻译器自己的改动记录（`translate()` 逐步申报），所以三类是分开的：", "",
             "- **结构等价（自动通过）**：符号、期间、字段、四则函数、指标展开、别名——同一个意思换写法；",
             "- **需复核**：三元、逻辑、百分号、Rank 窗口、模糊窗口、中文写法——依赖原文口径或前提；",
             "- **疑似错译**：扣除已申报改动后，算子账或数字账**仍有差异**。", "",
             "| 结论 | 条数 |", "|---|---:|"]
    for key, count in report["verdicts"].items():
        lines.append(f"| {key} | {count} |")
    lines += ["", "## 需复核的语义规则（命中条数）", "", "| 规则 | 条数 | 判据 |", "|---|---:|---|"]
    for key, count in report["semantic_rules"].items():
        lines.append(f"| {key} | {count} | {SEMANTIC.get(key, '')} |")
    lines += ["", "## 全部被用到的转写步骤（命中条数）", "", "| 步骤 | 条数 |", "|---|---:|"]
    for key, count in report["all_rules"].items():
        lines.append(f"| {STEP_LABELS.get(key, key)} | {count} |")
    for verdict in ("疑似错译", "需复核"):
        subset = [item for item in report["items"] if item["verdict"] == verdict]
        if not subset:
            continue
        lines += ["", f"## {verdict}（{len(subset)} 条）", "",
                  "| 因子 | 语义规则 | 原文 | 翻译后 |", "|---|---|---|---|"]
        for item in subset[:300]:
            lines.append(f"| `{item['factor_id']}` | {', '.join(item['semantic'])} | "
                         f"`{item['original'][:70].replace('|', '/')}` | "
                         f"`{item['translated'][:70].replace('|', '/')}` |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
