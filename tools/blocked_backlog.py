#!/usr/bin/env python3
"""剩余卡点清单：字段、写法、算子三组，逐条给「卡在哪 + 建议处置 + 出处」。

    python3 tools/blocked_backlog.py [--dictionary PATH] [--json OUT] [--csv OUT] [--report OUT]

与 window_backlog 分工：那份专管窗口/参数，这份管其余三类。分类与建议都是机械判据，
需要拍板的点写进报告开头；出处一律照抄字典里的链接字段，不自造来源。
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
CJK = re.compile(r"[\u4e00-\u9fff]")

#: 字段名 → 建议处置。只写机械可判的；认不出的落到 other，逐条看。
FIELD_ADVICE = {
    "sector": "要行业细分数据的行业分类（一级 industry 已有，细分行业没有）→ 接入数据或改用 industry",
    "subindustry": "同上：需要细分行业分类数据",
    "ret_1m": "写成 `close / delay(close, 21) - 1`（同族条目 1 月窗口就是 21 天）",
    "ret_3m": "写成 `close / delay(close, 63) - 1`（3 月 = 63 天）",
    "volatility_1m": "写成 `ts_std(returns, 21) * sqrt(252)`",
    "volatility_3m": "写成 `ts_std(returns, 63) * sqrt(252)`",
    "avg_amount_1m": "写成 `ts_mean(amount, 21)`",
    "avg_turnover_21d": "写成 `ts_mean(turn, 21)`",
    "avg_turnover_60d": "写成 `ts_mean(turn, 60)`",
    "avg_turnover_252d": "写成 `ts_mean(turn, 252)`",
    "bollinger_upper_20_2": "布林带上轨：用指标展开 `BOLL_UP(close, 20, 2)`",
    "bollinger_lower_20_2": "布林带下轨：用指标展开 `BOLL_DN(close, 20, 2)`",
    "up_move": "RSI 的上涨幅度：写成 `max(delta(close, 1), 0)`",
    "down_move": "RSI 的下跌幅度：写成 `max(-delta(close, 1), 0)`",
    "total_shares": "总股本字段（本库只有 float_shares）→ 接入数据或改用流通股本并写明口径",
    "eps_yoy": "每股收益同比：需要 eps 的同比字段或两期报表数据",
    "revenue_yoy": "营业收入同比：需要收入同比字段（本库有 np_yoy 可参考口径）",
    "profit_yoy": "净利润同比：可直接用已登记的 `np_yoy`",
    "w1": "加权和的权重未给出 → 权重需显式（复合因子的权重是研究侧决定）",
    "w2": "同 w1：权重需显式",
    "w3": "同 w1：权重需显式",
    "w_1": "同 w1：权重需显式",
    "w_2": "同 w1：权重需显式",
    "w_3": "同 w1：权重需显式",
}
OP_ADVICE = {
    "dl_predict": "深度模型推理：离线算成字段再引用，不补算子",
    "sde_vol": "随机微分方程模型：离线算成字段",
    "expected_component": "一致预期分解：需要分析师预期数据与模型估计",
    "fama_macbeth": "横截面回归流程：属验证器/研究流程，不是逐行算子",
    "map_to_equity": "债券信号映射到股票：需要映射表，离线落成字段",
    "pca": "降维模型：离线算成字段",
    "predict": "模型预测：离线算成字段",
    "Transformer": "模型类，不补算子",
    "llm_tag": "文本模型打标：离线落成字段（本库已有 text_* 字段的位置）",
    "Amount": "字段名写法：应写 `amount`",
    "SharpeRatio": "写成 `ts_mean(returns, n) / ts_std(returns, n) * sqrt(252)`（窗口需显式）",
    "MoneyFlow": "口径待确认（见指标表 needs_confirm）",
    "net_profit_yoy": "直接用已登记的 `np_yoy`",
    "Growth": "原文是方法名，不是算子或字段",
    "industry": "行业分类由字段提供，不需要算子",
}

TITLES = {"prose": "非公式：方法描述（等研究侧给写法）", "field": "缺字段 / 字段名不认",
          "syntax": "写法待修（转录截断或结构不支持）", "testdata": "测试参考值生成失败（工程待修）",
          "op": "缺算子（多为模型类）", "other": "其它"}


def classify(result) -> str:
    return {
        "BLOCKED_FIELD": "field",
        "BLOCKED_OP": "op",
        "BLOCKED_SYNTAX": "syntax",
        "BLOCKED_DATA": "testdata",
        "BLOCKED_PROSE": "prose",
    }.get(result.status, "other")


def advice_for(group: str, reason: str, formula: str) -> str:
    missing = re.findall(r"未登记字段：(.+)", reason)
    if group == "field" and missing:
        names = [name.strip() for part in missing for name in part.split(",")]
        tips = {FIELD_ADVICE[name] for name in names if name in FIELD_ADVICE}
        unknown = [name for name in names if name not in FIELD_ADVICE]
        text = "；".join(sorted(tips))
        if unknown:
            text = (text + "；" if text else "") + "未归类字段：" + "、".join(unknown) + "（需回原文确认口径）"
        return text
    if group == "op":
        names = [name.strip() for part in re.findall(r"未登记算子：(.+)", reason) for name in part.split("、")]
        return "；".join(sorted({OP_ADVICE.get(name, f"`{name}` 先确认是模型、字段还是真算子") for name in names}))
    if group == "syntax":
        if CJK.search(formula) and not re.search(r"[A-Za-z_]+\s*\(", formula):
            return "原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段"
        if result_nodes(reason):
            match = re.search(r"不支持的语法节点 (\w+)", reason)
            return f"用了 `{match.group(1)}` 这类结构 → 改成 `if_else` / 比较运算，或拆成多条"
        if "只支持 + - * /" in reason:
            return "含不支持的运算符（如自定义符号）→ 改成四则与幂次写法"
        if "unmatched" in reason or "invalid syntax" in reason:
            return "括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号）"
        return "写法未显式化"
    if group == "testdata":
        return "表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项）"
    if group == "prose":
        return "原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段"
    return "逐条看"


def result_nodes(reason: str) -> bool:
    return "不支持的语法节点" in reason


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dictionary", type=Path, default=DEFAULT)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    rows = list(csv.DictReader(args.dictionary.open(encoding="utf-8")))
    with ThreadPoolExecutor(args.workers) as pool:
        results = list(pool.map(compile_record, rows))
    items = []
    for row, result in zip(rows, results):
        group = classify(result)
        if result.status.startswith("COMPILED") or result.status == "BLOCKED_WINDOW" \
                or result.status == "BLOCKED_EMPTY" or result.status == "BLOCKED_MODEL":
            continue
        reason = result.reason or ""
        formula = (row.get("formula_expr") or "").strip()
        items.append({
            "factor_id": row.get("factor_id", ""), "name_cn": row.get("name_cn", ""),
            "group": group, "status": result.status, "reason": reason[:120],
            "advice": advice_for(group, reason, formula), "formula_expr": formula[:200],
            "factor_set": row.get("factor_set", ""),
            "source": (row.get("link_original") or row.get("link_archive") or "")[:200],
        })
    counts = collections.Counter(item["group"] for item in items)
    report = {"dictionary": str(args.dictionary), "records": len(rows), "items": items,
              "groups": dict(sorted(counts.items(), key=lambda kv: -kv[1]))}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["因子ID", "中文名", "分组", "编译器状态", "卡点", "建议处置", "原文公式", "因子集", "出处"])
            for item in items:
                writer.writerow([item["factor_id"], item["name_cn"], TITLES.get(item["group"], item["group"]),
                                 item["status"], item["reason"], item["advice"],
                                 item["formula_expr"], item["factor_set"], item["source"]])
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(markdown(report), encoding="utf-8")
    print(" | ".join(f"{TITLES[k]}={v}" for k, v in report["groups"].items()), "| 合计", len(items))
    return 0


def markdown(report: dict) -> str:
    lines = ["# 剩余卡点清单：字段 / 写法 / 算子（自动生成）", "",
             f"字典：`{report['dictionary']}`，共 {report['records']} 条。", "",
             "窗口/参数那一类在 `docs/window_backlog.md`；本清单是其余三类。"
             "分组与建议都是机械判据（按编译器状态与字段名/算子名对照），**需要研究侧给口径的条目已逐条标出**。", "",
             "| 分组 | 条数 |", "|---|---:|"]
    for key, count in report["groups"].items():
        lines.append(f"| {TITLES.get(key, key)} | {count} |")
    for key, count in report["groups"].items():
        lines += ["", f"## {TITLES.get(key, key)}（{count} 条）", "",
                  "| 因子 | 中文名 | 卡点 | 建议处置 | 原文公式（截断） | 出处 |", "|---|---|---|---|---|---|"]
        for item in report["items"]:
            if item["group"] != key:
                continue
            lines.append(f"| `{item['factor_id']}` | {item['name_cn']} | "
                         f"{item['reason'].replace('|', '/')[:56]} | {item['advice'].replace('|', '/')[:90]} | "
                         f"`{item['formula_expr'].replace('|', '/')[:70]}` | "
                         f"{(item['source'] or item['factor_set']).replace('|', '/')[:52]} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
