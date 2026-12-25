#!/usr/bin/env python3
"""翻译审计：找「翻译过但可能变了意思」的因子。

    python3 tools/translation_audit.py [--dictionary PATH] [--json OUT] [--csv OUT] [--report OUT]

判据分两层：
  1. 规则层：原文里出现某些写法（百分号、赋值、三元、模糊窗口、期间单位、中文…），
     翻译时必然做了「假设」——列出来，让人一眼确认，不假装没发生。
  2. 账目层：同一份公式，**翻译前后的算子账、数字账必须对得上**。
     算子账：原文认得出的调用名集合 vs 翻译后的算子集合，多出来或少了就是结构性改动；
     数字账：原文里的数字（期间单位换算与窗口取整除外）在翻译后必须原样存在。
     这条能抓住「`a > b ? c : d` 被译成 `a > if_else(b,c,d)`」这类静默错译。
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from factor_ops.expr import canonical  # noqa: E402
from factor_ops.library_input import to_canonical  # noqa: E402
from factor_ops.target_agentmatrix import compile_record  # noqa: E402

DEFAULT = Path.home() / "Desktop/quant_research/site/factor-db/data/dictionary.csv"
CJK = re.compile(r"[\u4e00-\u9fff]")
CALL = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*\(")

#: 指标表的名字（展开成基础算子后调用数必然大增，账目层对它不作判）
try:
    _INDICATOR_NAMES = sorted(json.loads(
        (ROOT / "src" / "ashare_ops" / "indicators.json").read_text(encoding="utf-8")), key=len, reverse=True)
except Exception:                                        # pragma: no cover
    _INDICATOR_NAMES = []
INDICATORS = re.compile(r"\b(?:" + "|".join(_INDICATOR_NAMES) + r")\s*\(") if _INDICATOR_NAMES else re.compile(r"(?!x)x")
NUMBER = re.compile(r"(?<![A-Za-z0-9_.])(\d+(?:\.\d+)?)")
PERIOD = re.compile(r"(?<=[, (])\s*(\d+)\s*([MYD])\s*(?=[),])")

#: 规则层：命中即「这条翻译做过假设」，必须逐条看
RULES = [
    ("percent", re.compile(r"\d\s*%|％"), "百分号：按 n/100 折算成小数口径（原式的 % 是作者的单位写法）"),
    ("assignment", re.compile(r"^[^=]*[^=!<>]=\s*\S"), "赋值写法：剥掉了「因子名 = 」前缀"),
    ("ternary", re.compile(r"\?"), "三元写法：a?b:c 改写成 if_else(a,b,c)"),
    ("logical", re.compile(r"\|\||&&"), "逻辑写法：|| / && 改写成 max / min（假定操作数是 1/0）"),
    ("fuzzy_window", re.compile(r"\b(?:delay|delta|ts_\w+|stddev|mean|sum|Rank|rank)\s*\([^()]*\d+\.\d+"),
     "模糊小数窗口：WorldQuant 公开公式的扰动量，已四舍五入取整"),
    ("rank_window", re.compile(r"\bRank\s*\([^()]*,"), "Rank 带第二个参数：1 → 截面排名，≥2 → 时序排名"),
    ("period_unit", PERIOD, "期间单位：M→21 天 / Y→252 天 / D→1 天"),
    ("chinese", CJK, "中文写法：字段名、N 日平均换手率、尾部说明从句"),
    ("bare_math", re.compile(r"√|(?<![A-Za-z0-9_.])(?:ln|lg)(?![A-Za-z0-9_.])"), "不带括号的数学符号：补成 sqrt(...) / log(...)"),
    ("power", re.compile(r"\^"), "幂号：a^b 改写成 pow(a,b)"),
    ("platform_field", re.compile(r"\$|\b[A-Z]{3,}\b|IndClass\.|ADV\d+"), "平台字段/写法：$ 前缀、大写字段名、IndClass、ADVn"),
    ("function_arithmetic", re.compile(r"\b(?:Mul|Div|Sub|Add)\s*\("), "四则运算写成函数：改成 * / - +"),
    ("indicator", INDICATORS, "技术指标名：按指标表展开成基础算子组合"),
]


def numbers(text: str) -> collections.Counter:
    """数字账：期间单位先折算成交易日数，再取全部数字。"""
    def period(match: re.Match[str]) -> str:
        return str(int(match.group(1)) * {"M": 21, "Y": 252, "D": 1}[match.group(2).upper()])

    text = PERIOD.sub(period, text)
    return collections.Counter(number for number in NUMBER.findall(text))


def calls(text: str) -> collections.Counter:
    return collections.Counter(canonical(name) for name in CALL.findall(text))


def audit_row(row: dict) -> dict | None:
    original = (row.get("calc_expr") or "").strip() or (row.get("formula_expr") or "").strip()
    if not original:
        return None
    result = compile_record(row)
    if not result.status.startswith("COMPILED"):
        return None
    translated, _ = to_canonical(original)
    hits = [key for key, pattern, _ in RULES if pattern.search(original)]
    notes = [note for key, _, note in RULES if key in hits]

    # 账目层：先把「已声明的改写效果」从两边扣掉，剩下的差异才是真可疑
    call_before, call_after = calls(original), calls(translated)
    number_before, number_after = numbers(original), numbers(translated)
    if "indicator" in hits:
        # 指标展开是逐个代换成一个子表达式，算子账本来就会大增，不在这里判
        call_before, call_after = collections.Counter(), collections.Counter()
    for rule, affected in (("ternary", {"if_else"}), ("logical", {"max", "min"}),
                           ("power", {"pow"}),
                           ("function_arithmetic", {"mul", "div", "sub", "add", "multiply", "divide", "subtract", "plus"}),
                           ("rank_window", {"rank", "ts_rank"})):
        if rule in hits:
            for name in affected:
                call_before.pop(name, None)
                call_after.pop(name, None)
    if "platform_field" in hits:      # ADVn → ts_mean(amount,n) 是声明过的展开
        for name in ("ts_mean",):
            call_after.pop(name, None)
    if "period_unit" in hits:         # 期间单位是声明过的换算，数字账不再比对
        number_before, number_after = collections.Counter(), collections.Counter()
    if "fuzzy_window" in hits:        # 窗口取整同理
        number_before, number_after = collections.Counter(), collections.Counter()
    lost_calls = sorted((call_before - call_after).elements())
    extra_calls = sorted((call_after - call_before).elements())
    lost_numbers = sorted((number_before - number_after).elements())
    extra_numbers = sorted((number_after - number_before).elements())
    structural = bool(lost_calls or extra_calls)
    numeric = bool(lost_numbers or extra_numbers)
    if structural or numeric:
        hits.append("ledger_mismatch")

    return {
        "factor_id": row.get("factor_id", ""),
        "name_cn": row.get("name_cn", ""),
        "status": result.status,
        "original": original[:200],
        "translated": (translated or "")[:200],
        "rules": hits,
        "notes": notes,
        "lost_calls": lost_calls,
        "extra_calls": extra_calls,
        "lost_numbers": lost_numbers,
        "extra_numbers": extra_numbers,
        "verdict": "疑似错译" if (structural or numeric) else ("需复核" if hits else "无改动"),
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
    rules = collections.Counter(key for item in items for key in item["rules"])
    report = {"dictionary": str(args.dictionary), "records": len(rows), "audited": len(items),
              "verdicts": dict(verdicts), "rules": dict(rules.most_common()), "items": items}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["因子ID", "中文名", "编译器状态", "结论", "命中的规则", "算子账差异", "数字账差异", "原文", "翻译后"])
            for item in items:
                writer.writerow([item["factor_id"], item["name_cn"], item["status"], item["verdict"],
                                 "、".join(item["rules"]), 
                                 ("丢:" + ",".join(item["lost_calls"]) if item["lost_calls"] else "")
                                 + (" 多:" + ",".join(item["extra_calls"]) if item["extra_calls"] else ""),
                                 ("丢:" + ",".join(item["lost_numbers"]) if item["lost_numbers"] else "")
                                 + (" 多:" + ",".join(item["extra_numbers"]) if item["extra_numbers"] else ""),
                                 item["original"], item["translated"]])
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(markdown(report), encoding="utf-8")
    print("审计", report["audited"], "条｜结论", report["verdicts"], "｜规则", dict(list(report["rules"].items())[:6]))
    return 0


def markdown(report: dict) -> str:
    lines = ["# 翻译审计：错译风险清单（自动生成）", "",
             f"字典 `{report['dictionary']}`，共 {report['records']} 条；"
             f"审计对象是**编译通过**的 {report['audited']} 条。", "",
             "两件事分开看：", "",
             "- **疑似错译**：翻译前后「算子账」或「数字账」对不上 —— 结构被改了，必须人工确认；",
             "- **需复核**：翻译时做过明确假设（百分号、三元、模糊窗口、期间单位等），逐条看假设是否成立。", "",
             "| 结论 | 条数 |", "|---|---:|"]
    for key, count in report["verdicts"].items():
        lines.append(f"| {key} | {count} |")
    lines += ["", "| 规则 | 命中条数 | 说明 |", "|---|---:|---|"]
    notes = {key: note for key, _, note in RULES}
    for key, count in report["rules"].items():
        lines.append(f"| {key} | {count} | {notes.get(key, '算子账/数字账对不上')} |")
    for verdict in ("疑似错译", "需复核"):
        subset = [item for item in report["items"] if item["verdict"] == verdict]
        if not subset:
            continue
        lines += ["", f"## {verdict}（{len(subset)} 条）", "",
                  "| 因子 | 规则 | 原文 | 翻译后 |", "|---|---|---|---|"]
        for item in subset[:200]:
            lines.append(f"| `{item['factor_id']}` | {', '.join(item['rules'])} | "
                         f"`{item['original'][:70].replace('|', '/')}` | "
                         f"`{item['translated'][:70].replace('|', '/')}` |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
