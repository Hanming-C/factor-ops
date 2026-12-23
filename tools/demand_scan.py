"""Which operator names do the library's formulas actually use, and how many are
covered by the ashare_ops registry?

    python3 tools/demand_scan.py [--dictionary PATH] [--json OUT]

Free-text formula columns are scanned with a call regex; `calc_expr` is parsed
with the same expression parser the compiler uses, so a name counts as covered
only when this library can actually evaluate it.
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
import ashare_ops as ops  # noqa: E402

DEFAULT_DICTIONARY = Path.home() / "Desktop/quant_research/site/factor-db/data/dictionary.csv"
CALL = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*\(")
TEXT_COLUMNS = ("formula", "formula_display", "formula_impl", "formula_latex", "calc_expr")


# 缺口归类表：名字 → 归属。原则是「怎么解决」而不是「叫什么」：
#   技术指标：通达信/技术分析复合指标，用现有基础算子逐项展开即可，不必新增算子
#   模型：需要训练或外部模型推理，算子库不承担
#   字段或写法：本来是字段名、比值或带下标的写法，应改写为字段或 ts_xxx(x, n)
BUCKETS = {
    "technical": [
                "AroonDown", "AR", "BIAS", "BOLL_DN", "BOLL_MID", "BOLL_UP", "BR", "BBI", "CCI",
        "CR", "CumulativeRange", "ADX", "ADXR", "DFMA_DIF", "DFMA_DIFMA", "DPO",
        "MADPO", "EMV", "MAEMV", "KTN_DN", "KTN_MID", "KTN_UP", "MAROC", "MASS",
        "MA_MASS", "MFI", "MTM", "MTMMA", "MoneyFlow", "OBV", "PDI", "MDI", "PSY",
        "PSYMA", "ROC", "RSI", "STD_TDX", "TAQ_DN", "TAQ_MID", "TAQ_UP", "TRMA",
        "TRIX", "VOSC", "VPT", "VR", "WR", "WVAD", "AroonDown", "AroonUp",
        "BearPower", "BullPower", "ATR",
    ],
    "model": [
        "dl_predict", "expected_component", "fama_macbeth", "jump_features",
        "map_to_equity", "pca", "predict", "sde_vol", "symbolic_regression", "llm_tag",
    ],
    "field_or_text": [
        "Amount", "PE", "net_profit_yoy", "mean20", "std60", "SharpeRatio",
    ],
}


def classify(missing: dict) -> dict:
    """把缺口按「解决办法」归类；未列名的留在 unclassified，不猜。"""
    label = {name: bucket for bucket, names in BUCKETS.items() for name in names}
    grouped: dict[str, dict[str, list[str]]] = {}
    for name, fids in missing.items():
        grouped.setdefault(label.get(name, "unclassified"), {})[name] = fids
    return grouped


def scan(dictionary: Path) -> dict:
    rows = list(csv.DictReader(dictionary.open(encoding="utf-8")))
    if not rows:
        raise SystemExit("字典为空：" + str(dictionary))
    names = set(ops.names())
    aliases = ops.catalog()["aliases"]
    used: dict[str, set[str]] = collections.defaultdict(set)
    parsed_ok = parsed_bad = 0
    for row in rows:
        fid = row.get("factor_id") or row.get("name_cn") or ""
        for column in TEXT_COLUMNS:
            text = (row.get(column) or "").strip()
            if not text:
                continue
            # LaTeX 的 \left( \right( 不是函数调用，先去掉再扫描
            text = re.sub(r"\\[A-Za-z]+", " ", text)
            for name in CALL.findall(text):
                if re.fullmatch(r"[a-z]", name) or name.isdigit():
                    continue
                used[name].add(fid)
        expression = (row.get("calc_expr") or "").strip()
        if expression:
            info = ops.analyze(expression)
            if info.error:
                parsed_bad += 1
            else:
                parsed_ok += 1
    covered = {}
    missing = {}
    for name, fids in used.items():
        key = ops.canonical(name) if name in aliases else None
        if key:
            covered[name] = sorted(fids)
        else:
            missing[name] = sorted(fids)
    grouped = classify(missing)
    return {
        "dictionary": str(dictionary),
        "buckets": {
            bucket: {
                "names": len(names),
                "factors": len(set().union(*names.values())) if names else 0,
                "detail": names,
            }
            for bucket, names in grouped.items()
        },
        "records": len(rows),
        "with_expression": parsed_ok + parsed_bad,
        "expression_parsed": parsed_ok,
        "expression_rejected": parsed_bad,
        "distinct_calls": len(used),
        "covered_calls": len(covered),
        "missing_calls": len(missing),
        "missing": dict(
            sorted(missing.items(), key=lambda item: (-len(item[1]), item[0]))
        ),
        "covered": dict(sorted(covered.items())),
    }


TITLES = {
    "technical": "技术指标名（用基础算子展开，不必新增算子）",
    "model": "模型类（算子库不承担）",
    "field_or_text": "字段或写法（应改写为字段 / ts_xxx(x, n)）",
    "unclassified": "尚未归类",
}


def markdown(report: dict) -> str:
    lines = [
        "# 因子库算子需求盘点（自动生成）",
        "",
        f"字典：`{report['dictionary']}`　记录 {report['records']} 条，"
        f"有机器表达式 {report['with_expression']} 条（解析通过 {report['expression_parsed']}、"
        f"被拒 {report['expression_rejected']}）。",
        "",
        f"公式里出现的不同函数名 {report['distinct_calls']} 个，"
        f"算子库已覆盖 {report['covered_calls']} 个，缺 {report['missing_calls']} 个。",
        "",
        "已覆盖只代表「本库能按这个名字求值」，不代表该因子已通过验证。",
        "",
        "## 缺口按解决办法归类",
        "",
        "| 类别 | 名字数 | 涉及因子数 |",
        "|---|---:|---:|",
    ]
    for bucket, item in report["buckets"].items():
        lines.append(f"| {TITLES.get(bucket, bucket)} | {item['names']} | {item['factors']} |")
    if "technical" in report["buckets"]:
        lines += ["", "技术指标名不是算子：在 `src/ashare_ops/indicators.json` 里用已登记算子写成表达式，"
                      "再由 `tools/indicator_expand.py` 生成 `docs/indicators.md`（含展开式与实跑状态）。"]
    for bucket, item in report["buckets"].items():
        lines += ["", f"### {TITLES.get(bucket, bucket)}", ""]
        detail = sorted(item["detail"].items(), key=lambda kv: (-len(kv[1]), kv[0]))
        lines.append("、".join(f"`{name}`（{len(fids)}）" for name, fids in detail))
    lines += ["", "## 已覆盖的名字", "", "、".join(f"`{n}`" for n in report["covered"])]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dictionary", type=Path, default=DEFAULT_DICTIONARY)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = scan(args.dictionary)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(text + "\n", encoding="utf-8")
    print(
        f"records={report['records']} expressions={report['with_expression']} "
        f"parsed={report['expression_parsed']} rejected={report['expression_rejected']}"
    )
    print(
        f"calls={report['distinct_calls']} covered={report['covered_calls']} "
        f"missing={report['missing_calls']}"
    )
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(markdown(report), encoding="utf-8")
    for name, fids in list(report["missing"].items())[:40]:
        print(f"  {name:24s} {len(fids):4d}  {'、'.join(fids[:3])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
