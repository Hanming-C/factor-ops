#!/usr/bin/env python3
"""字典 → 目标验证器原生提交：编译到目标词汇，再用目标验证器本体验。

    # 全量：编译 + 目标算子执行 + 逐点比对 + 上游 validate_submission
    python3 tools/native_sync.py --dictionary ~/Desktop/quant_research/site/factor-db/data/dictionary.csv \
        --out build/native_bundles

    # 只做编译体检（不跑验证器，快）
    python3 tools/native_sync.py --dictionary ... --compile-only

    # CI 口径：任何有公式的记录没编译成原生公式就非零退出
    python3 tools/native_sync.py --dictionary ... --compile-only --require-complete

产物：
    <out>/<slug>/{factor.py,spec.json,test_factor.py}
    <out>/native_report.json     逐条：状态、目标公式、比对结果、上游检查明细
    <out>/native_gaps.json       没进原生词汇的算子/字段缺口（= 要补的算子清单）
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from factor_ops import __version__, native, upstream  # noqa: E402
from factor_ops.native_verify import verify_bundle  # noqa: E402


def load_dictionary(path: Path) -> list[dict]:
    with Path(path).expanduser().open(encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dictionary", default=str(Path.home() / "Desktop/quant_research/site/factor-db/data/dictionary.csv"))
    parser.add_argument("--out", default=str(ROOT / "build" / "native_bundles"))
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--compile-only", action="store_true", help="不跑目标算子与验证器，只做词汇降级")
    parser.add_argument("--no-validator", action="store_true", help="跑目标算子与逐点比对，但不调上游 validate_submission")
    parser.add_argument("--require-complete", action="store_true", help="有公式却没变成原生公式就退出 1")
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    records = load_dictionary(Path(args.dictionary))
    if args.limit:
        records = records[: args.limit]

    entries: list[dict] = []
    statuses: Counter[str] = Counter()
    for record in records:
        factor_id = str(record.get("factor_id") or "").strip()
        expression = str(record.get("calc_expr") or "").strip()
        bundle = native.compile_record(record, with_golden=not args.compile_only)
        entry = {
            "factor_id": factor_id,
            "slug": bundle.slug,
            "status": bundle.status,
            "expression": bundle.expression or expression,
            "source_column": "calc_expr" if expression else ("formula_expr" if bundle.expression else ""),
            "native_formula": bundle.formula,
            "required_fields": bundle.required,
            "missing": bundle.missing,
            "requires_patch": bundle.requires_patch,
            "notes": bundle.notes,
            "reason": bundle.reason,
        }
        if bundle.compiled:
            directory = out / bundle.slug
            directory.mkdir(parents=True, exist_ok=True)
            for name, text in bundle.files.items():
                (directory / name).write_text(text, encoding="utf-8")
            if not args.compile_only:
                entry["verification"] = verify_bundle(directory, expression,
                                                      upstream_validator=not args.no_validator)
                entry["status"] = {
                    "passed": "NATIVE_VERIFIED",
                    "mismatch": "NATIVE_MISMATCH",
                    "blocked_window": "NATIVE_DEMO_WINDOW",
                    "unverified": "NATIVE_UNVERIFIED",
                    "blocked_data": "NATIVE_DATA",
                    "failed": "NATIVE_FAILED",
                }[entry["verification"]["status"]]
        statuses[entry["status"]] += 1
        entries.append(entry)

    patch_ops: dict[str, list[str]] = {}
    for item in entries:
        for name in item.get("requires_patch") or []:
            patch_ops.setdefault(name, []).append(item["factor_id"])

    gaps: dict[str, list[str]] = {}
    field_gaps: dict[str, list[str]] = {}
    for item in entries:
        if item["status"] == "BLOCKED_FIELDS":
            bucket = field_gaps
        elif item["status"] == "BLOCKED_MODEL":
            continue  # 模型类没有“缺的算子”，理由在 reason 里
        else:
            bucket = gaps
        for name in item["missing"]:
            bucket.setdefault(name, []).append(item["factor_id"])
    model_rows = [{"factor_id": item["factor_id"], "reason": item["reason"]}
                  for item in entries if item["status"] == "BLOCKED_MODEL"]

    native_states = ("NATIVE_OK", "NATIVE_VERIFIED", "NATIVE_DATA", "NATIVE_DEMO_WINDOW",
                     "NATIVE_UNVERIFIED", "NATIVE_MISMATCH")
    with_formula = sum(1 for item in entries if item["expression"])
    compiled_native = sum(statuses.get(name, 0) for name in native_states)
    verified_native = statuses.get("NATIVE_VERIFIED", 0)
    ratio = lambda n: round(n / with_formula, 4) if with_formula else None  # noqa: E731

    report = {
        "tool": f"factor-ops {__version__}",
        "generated_at": __import__("datetime").datetime.now().astimezone().isoformat(timespec="seconds"),
        "upstream": upstream.status(),
        "dictionary": str(Path(args.dictionary).expanduser()),
        "stage": "compile-only" if args.compile_only else ("no-validator" if args.no_validator else "full"),
        "counts": dict(statuses),
        "with_formula": with_formula,
        "native_compiled": compiled_native,
        "native_compiled_ratio": ratio(compiled_native),
        "native_verified": verified_native,
        "native_verified_ratio": ratio(verified_native),
        "operator_gaps": {name: sorted(ids) for name, ids in sorted(gaps.items())},
        "field_gaps": {name: sorted(ids) for name, ids in sorted(field_gaps.items())},
        "patch_ops": {name: sorted(ids) for name, ids in sorted(patch_ops.items())},
        "model_blocked": model_rows,
        "depends_on_patch": sum(1 for item in entries if item.get("requires_patch")),
        "entries": entries,
    }
    (out / "native_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "native_gaps.json").write_text(json.dumps(
        {"operators": report["operator_gaps"], "fields": report["field_gaps"]},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    done, verified = report["native_compiled"], report["native_verified"]
    print(json.dumps({
        "upstream_commit": (report["upstream"].get("commit") or "")[:12],
        "records": len(entries),
        "with_formula": with_formula,
        "counts": dict(statuses),
        "native_compiled": done,
        "native_compiled_ratio": round(done / with_formula, 4) if with_formula else None,
        "native_verified": verified,
        "native_verified_ratio": round(verified / with_formula, 4) if with_formula else None,
        "operator_gaps": {name: len(ids) for name, ids in report["operator_gaps"].items()},
        "field_gaps": {name: len(ids) for name, ids in report["field_gaps"].items()},
        "depends_on_patch": report["depends_on_patch"],
        "model_blocked": len(report["model_blocked"]),
        "report": str(out / "native_report.json"),
    }, ensure_ascii=False, indent=2))
    if args.require_complete and done != with_formula:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
