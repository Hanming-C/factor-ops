#!/usr/bin/env python3
"""窗口/参数待确认清单：把编译卡在这一步的因子逐条摊开，给出建议处置与出处。

    python3 tools/window_backlog.py [--dictionary PATH] [--json OUT] [--csv OUT] [--report OUT]

只做三件事：跑编译、按「卡在哪」分组、把原文写法与出处抄下来。
分组与建议处置都是**机械判据**（见 GROUPS 的 when），不替研究侧拍板；
需要拍板的点写在报告开头，逐条标出。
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
#: 来源原文里的算子名 → 本库算子名，只用于结构比对（不是转写）
SOURCE = ROOT / "reports" / "source_formulas"


def calls(text: str, name: str) -> list[str]:
    """取出 ``name(...)`` 调用的参数串（按括号配对，能处理嵌套）。"""
    found, pattern = [], re.compile(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"\s*\(", re.I)
    for match in pattern.finditer(text or ""):
        depth, position = 0, match.end() - 1
        while position < len(text):
            if text[position] == "(":
                depth += 1
            elif text[position] == ")":
                depth -= 1
                if depth == 0:
                    break
            position += 1
        found.append(text[match.end():position])
    return found


def windows_of(text: str, name: str) -> list[int]:
    """调用的末位整数参数，作为窗口读出来。"""
    result = []
    for arguments in calls(text, name):
        parts = [part.strip() for part in arguments.rsplit(",", 1)]
        if len(parts) == 2 and re.fullmatch(r"-?\d+", parts[1]):
            result.append(int(parts[1]))
    return result


def compare_source(formula: str, factor_id: str) -> tuple[str, str, str]:
    """与来源原文对照 RANK / TSRANK 结构：返回（结构结论，原文公式，说明）。"""
    match = re.search(r"国泰君安191 Alpha#(\d+)", factor_id)
    path = SOURCE / "guotai191.json"
    if not match or not path.is_file():
        return "unchecked", "", "来源原文表未收录这一行"
    number = str(int(match.group(1)))   # 字典里是 Alpha#001，原文表里是 1
    paper = json.loads(path.read_text(encoding="utf-8"))["formulas"].get(number, "")
    if not paper:
        return "unchecked", "", "来源原文表在分页处缺这一行，需回 PDF 表 6 核对"
    asked = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*\s*\(", paper, re.I))
    if not re.search(r"(TSRANK|RANK)\s*\(", paper, re.I) and re.search(r"Rank\s*\(", formula, re.I):
        # 原文表这一行被表格分页截断（认不到 RANK），不能当成字典写错
        return "unchecked", paper, "原文表该行提取不完整（未含 RANK），需回 PDF 表 6 核对"
    if len(paper) < 0.4 * len(formula):
        return "unchecked", paper, "原文表该行疑似截断，需回 PDF 表 6 核对"
    paper_plain = len(calls(paper, "RANK"))
    paper_tsrank = windows_of(paper, "TSRANK")
    dict_windows = windows_of(formula, "Rank")
    dict_ones = sorted(value for value in dict_windows if value == 1)
    dict_multi = sorted(value for value in dict_windows if value >= 2)
    ok = (len(dict_ones) == paper_plain and dict_multi == sorted(paper_tsrank)
          and len(dict_windows) == paper_plain + len(paper_tsrank))
    note = (f"原文 RANK×{paper_plain}、TSRANK{paper_tsrank}；字典 Rank 窗{ sorted(dict_windows) }"
            + ("" if ok else "（对不上，需逐条回原文）"))
    return ("match" if ok else "mismatch"), paper, note
FLOAT_WINDOW = re.compile(r"(?<=, )\d+\.\d+(?=\))")
RANK_CALL = re.compile(r"\b[Rp]ank\s*\([^()]*,")

GROUPS = [
    ("fuzzy_window", "模糊小数窗口",
     "WorldQuant 公开公式里的窗口被扰动成小数（如 2.72412、49.6054），引擎只接受正整数",
     "需拍板取整规则；建议四舍五入到最近整数并在报告里保留原值"),
    ("rank_with_window", "rank 多带一个窗口参数",
     "来源写 `Rank(x, n)`；本库 `rank(x)` 只做截面排名，多出的一律报错",
     "与来源原文逐条对照后：`Rank(x, 1)` 对应原文的截面 RANK、`Rank(x, n≥2)` 对应原文的 TSRANK(·, n)，"
     "建议分别映射为 `rank(x)` 与 `ts_rank(x, n)`（需拍板；结构对不上的逐条回原文）"),
    ("time_series_regression", "对时间回归缺自变量",
     "来源写 `Slope(x, n)` / `Resi(x, n)` / `Rsquare(x, n)`，是 x 对时间轴的回归；本库 `ols_*` 是双变量",
     "建议新增单变量时间回归算子 `ts_slope` / `ts_resi` / `ts_rsquare`（等价于自变量取窗口序号）"),
]


def classify(reason: str, formula: str) -> tuple[str, str]:
    if FLOAT_WINDOW.search(formula or ""):
        return "fuzzy_window", GROUPS[0][3]
    if RANK_CALL.search(formula or "") or "Rank()" in (reason or "") or "pricerank()" in (reason or ""):
        return "rank_with_window", GROUPS[1][3]
    if re.search(r"\b(slope|resi|rsquare)\s*\(", formula or "", re.I):
        return "time_series_regression", GROUPS[2][3]
    return "other", ""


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
        if result.status != "BLOCKED_WINDOW":
            continue
        formula = (row.get("formula_expr") or "").strip()
        group, advice = classify(result.reason, formula)
        structure, source_formula, structure_note = compare_source(formula, row.get("factor_id", ""))
        items.append({
            "factor_id": row.get("factor_id", ""),
            "name_cn": row.get("name_cn", ""),
            "group": group,
            "reason": (result.reason or "").split("（回原文")[0],
            "advice": advice,
            "formula_expr": formula,
            "calc_expr": (row.get("calc_expr") or "").strip(),
            "decimal_windows": sorted(set(FLOAT_WINDOW.findall(formula))),
            "rounding": {value: int(round(float(value)))
                         for value in sorted(set(FLOAT_WINDOW.findall(formula)))},
            "definition": (row.get("definition") or "")[:160],
            "structure": structure,
            "structure_note": structure_note,
            "source_formula": source_formula[:400],
            "source": (row.get("link_original") or row.get("link_archive") or "")[:200],
            "factor_set": row.get("factor_set", ""),
            "data_source": (row.get("data_source") or "")[:120],
        })
    counts = collections.Counter(item["group"] for item in items)
    structures = collections.Counter(item["structure"] for item in items)
    report = {"dictionary": str(args.dictionary), "blocked_window": len(items),
              "groups": dict(sorted(counts.items(), key=lambda kv: -kv[1])),
              "structures": dict(structures), "items": items}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, lineterminator="\n")   # 交给 git 的文本按 LF，别留 \r
            writer.writerow(["因子ID", "中文名", "卡点分组", "编译器报的卡点", "建议处置",
                             "原文公式", "模糊窗口→建议取整", "字典定义", "出处"])
            for item in items:
                writer.writerow([item["factor_id"], item["name_cn"], item["group"], item["reason"],
                                 item["advice"], item["formula_expr"],
                                 "；".join(f"{k}→{v}" for k, v in item["rounding"].items()),
                                 item["definition"], item["source"]])
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(markdown(report), encoding="utf-8")
    print(" | ".join(f"{k}={v}" for k, v in report["groups"].items()),
          "| 合计", len(items))
    print("与来源原文的结构对照：", " ".join(f"{k}={v}" for k, v in report["structures"].items()))
    return 0


EVIDENCE = {
    "rank_with_window": "来源原文（国泰君安《数量化专题93》表 6，文献库存档 PDF）写 `RANK(x)` 单参数（截面）"
                        "与 `TSRANK(x, n)` 带窗口（时序）；Qlib 的 `Rank(feature, N)` 按它自己的 ops.py 定义"
                        "是 Rolling Rank（时序百分位）。两者名字相同、语义不同，这正是自动转写必须停下的地方。",
    "fuzzy_window": "来源 factor_set「WorldQuant 101（华泰多因子11 测试）」：公开公式的窗口是扰动量"
                    "（同一算子在不同条目里写成 2.72412 / 4.79344 / 49.6054），不是真实整数窗口。",
    "time_series_regression": "Qlib `qlib/data/ops.py`：`Slope(feature, N)` 是 feature 与时间序号 [1..N] 的回归斜率，"
                              "`Resi` / `Rsquare` 同理；本库 `ols_slope(y, x, d)` 是双变量回归，签名不同，不能硬套。",
}


def markdown(report: dict) -> str:
    titles = {key: (title, why, advice) for key, title, why, advice in GROUPS}
    structures = report.get("structures", {})
    lines = ["# 窗口 / 参数待确认清单（自动生成）", "",
             f"字典：`{report['dictionary']}`", "",
             f"编译卡在「窗口/参数」这一步的因子共 **{report['blocked_window']}** 条。"
             "分组、原文对照与建议都由机械判据得出，**取整规则与是否新增算子需要拍板**。", "",
             "## 需要拍板的三件事", "",
             "1. **模糊小数窗口怎么取整**（37 条，WorldQuant 公开公式的扰动量）：建议四舍五入到最近整数，"
             "原值保留在清单里可回溯。",
             "2. **`Rank(x, n)` 怎么落地**（74 条）：与来源原文逐条对照后，`Rank(x, 1)` 对应原文的截面 `RANK(x)`、"
             "`Rank(x, n≥2)` 对应原文的 `TSRANK(x, n)`。建议分别映射为 `rank(x)` 与 `ts_rank(x, n)`。",
             "3. **是否新增单变量时间回归算子**（22 条）：来源写 `Slope/Resi/Rsquare(x, n)`，需要对时间轴回归，"
             "建议新增 `ts_slope` / `ts_resi` / `ts_rsquare`。",
             "",
             "## 分组与建议处置", "",
             "| 分组 | 条数 | 为什么卡住 | 建议处置 |", "|---|---:|---|---|"]
    for key, count in report["groups"].items():
        if key in titles:
            title, why, advice = titles[key]
            lines.append(f"| {title} | {count} | {why} | {advice} |")
        else:
            lines.append(f"| 其它 | {count} | 见下表逐条 | 逐条看 |")
    lines += ["", "## 与来源原文的结构对照", "",
              "对 `Rank(x, n)` 这一组，逐条把字典写法与来源原文的 `RANK` / `TSRANK` 结构做机械比对：", "",
              f"结构一致 **{structures.get('match', 0)}** 条、结构对不上 **{structures.get('mismatch', 0)}** 条、"
              f"原文表未覆盖或该行提取不完整 **{structures.get('unchecked', 0)}** 条"
              "（原文表 191 条中解析到 130 条，缺行处一律标注未核对，不当成字典写错）。"]
    for key, count in report["groups"].items():
        title = titles[key][0] if key in titles else "其它（逐条）"
        lines += ["", f"## {title}（{count} 条）", ""]
        if key in EVIDENCE:
            lines += [f"> 判据与出处：{EVIDENCE[key]}", ""]
        if key == "rank_with_window":
            lines += ["这一组每条编译器报的都是同一句「`Rank()` 窗口或参数不匹配：too many positional arguments」，"
                      "所以下表省掉卡点列。", ""]
        if key == "rank_with_window":
            # 这一组每行的卡点完全相同，PDF 里再放一列会把表挤出版心，列名与卡点写在正文里
            lines += ["| 因子 | 字典写法（截断） | 来源原文（截断） | 结构 |", "|---|---|---|---|"]
        else:
            lines += ["| 因子 | 中文名 | 原文公式（截断） | 卡点 | 出处 |", "|---|---|---|---|---|"]
        for item in report["items"]:
            if item["group"] != key:
                continue
            formula = item["formula_expr"].replace("|", "/")[:110]
            reason = item["reason"].replace("|", "/")[:40]
            source = (item["source"] or item["factor_set"]).replace("|", "/")[:60]
            if key == "rank_with_window":
                # PDF 版心有限：正文里截到 46 字，完整串在 CSV 与 JSON 里
                source_formula = (item["source_formula"] or "（原文表未覆盖）").replace("|", "/")[:46]
                short = formula.replace("|", "/")[:46]
                label = {"match": "一致", "mismatch": "对不上", "unchecked": "未核对"}[item["structure"]]
                lines.append(f"| `{item['factor_id']}` | `{short}` | `{source_formula}` | {label} |")
            else:
                lines.append(f"| `{item['factor_id']}` | {item['name_cn']} | `{formula}` | {reason} | {source} |")
    decimals = collections.Counter()
    for item in report["items"]:
        for value, rounded in item["rounding"].items():
            decimals[(value, rounded)] += 1
    if decimals:
        lines += ["", "## 模糊窗口 → 建议取整", "",
                  "| 原文窗口 | 建议取整 | 出现条数 |", "|---|---:|---:|"]
        for (value, rounded), count in sorted(decimals.items(), key=lambda kv: -kv[1]):
            lines.append(f"| {value} | {rounded} | {count} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
