#!/usr/bin/env python3
"""把本库因子字典批量编译成目标仓库的提交目录（submissions 三文件契约）。

只写自己的 build 目录，不碰对方仓库任何文件。

用法：
    python3 tools/compile_agentmatrix.py \
        --dictionary ~/Desktop/factor-catalog/factor-db/data/dictionary.csv \
        --out build/agentmatrix_bundles
    python3 tools/compile_agentmatrix.py --dictionary ... --only HM:VOL_20,HM:BETA_252
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from factor_ops.target_agentmatrix import (  # noqa: E402
    DEMO_COLUMNS, TARGET_CONTRACT, TARGET_NAME, compile_record,
)


def load_dictionary(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dictionary", required=True)
    parser.add_argument("--out", default=str(ROOT / "build" / "agentmatrix_bundles"))
    parser.add_argument("--only", default="", help="逗号分隔的 factor_id 或目录名")
    parser.add_argument("--library-version", default="1.0.0")
    args = parser.parse_args()

    records = load_dictionary(Path(args.dictionary))
    wanted = {item.strip() for item in args.only.split(",") if item.strip()}
    out_dir = Path(args.out)

    rows: list[dict] = []
    written = 0
    for record in records:
        result = compile_record(record, library_version=args.library_version)
        if wanted and result.factor_id not in wanted and result.slug not in wanted:
            continue
        if result.compiled:
            directory = out_dir / result.slug
            directory.mkdir(parents=True, exist_ok=True)
            for name, text in result.files.items():
                (directory / name).write_text(text, encoding="utf-8")
            (directory / "manifest.json").write_text(
                json.dumps(result.manifest(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            written += 1
        rows.append({
            "factor_id": result.factor_id,
            "factor_name": result.slug,
            "status": result.status,
            "demo_ready": result.demo_ready,
            "required_fields": " ".join(result.required_fields),
            "functions": " ".join(result.functions),
            "library_fields": " ".join(result.fields),
            "expression": result.expression,
            "reason": result.reason,
        })

    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "target": TARGET_NAME,
        "target_contract": TARGET_CONTRACT,
        "demo_columns": list(DEMO_COLUMNS),
        "dictionary": str(Path(args.dictionary).resolve()),
        "total": len(rows),
        "counts": {status: sum(1 for row in rows if row["status"] == status)
                   for status in sorted({row["status"] for row in rows})},
        "bundles_written": written,
        "out": str(out_dir.resolve()),
        "rows": rows,
    }
    (out_dir / "compile_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (out_dir / "compile_report.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else ["factor_id"])
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({key: report[key] for key in ("total", "counts", "bundles_written", "out")},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
