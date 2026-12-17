#!/usr/bin/env python3
"""新增因子自动入库后的增量同步：编译 → 验证 → 状态 → 待办 → 报告。

这是「没有人的那一环」：以后字典里又有带公式的新因子进来，跑这一条命令就够，
新增/变更的重编重验、阻断的自动进待办、补齐条件后自动转产物、消失的标 RETIRED。

用法：
    # 只编译（快，适合每次入库后跑）
    python3 tools/agentmatrix_sync.py --dictionary ~/Desktop/factor-catalog/factor-db/data/dictionary.csv

    # 编译 + 七项验证 + 导出可提交产物
    python3 tools/agentmatrix_sync.py --dictionary ... \
        --teacher-repo ~/Desktop/agentmatrix-research \
        --panel ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_ohlc.parquet \
        --benchmark ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_index_daily.parquet \
        --export build/submissions_ready

    # 全量重建（忽略指纹，全部重编重验）
    python3 tools/agentmatrix_sync.py --dictionary ... --full
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from factor_ops.target_sync import sync  # noqa: E402
from factor_ops.target_verify import load_reference  # noqa: E402


def load_dictionary(path: Path) -> list[dict]:
    with Path(path).expanduser().open(encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dictionary",
                        default=str(Path.home() / "Desktop/factor-catalog/factor-db/data/dictionary.csv"))
    parser.add_argument("--out", default=str(ROOT / "build" / "agentmatrix_bundles"))
    parser.add_argument("--state", default="")
    parser.add_argument("--teacher-repo", default="")
    parser.add_argument("--panel", default="")
    parser.add_argument("--benchmark", default="")
    parser.add_argument("--export", default="", help="把 READY 产物复制成干净的 submissions 目录树")
    parser.add_argument("--full", action="store_true", help="忽略指纹，全部重编重验")
    parser.add_argument("--no-verify", action="store_true")
    parser.add_argument('--require-complete', action='store_true',help='任何非空公式未编译则返回非零；只用于编译检查')
    args = parser.parse_args()
    if args.require_complete and (not args.no_verify or args.export):
        parser.error('--require-complete 须配 --no-verify 且不能导出')

    records = load_dictionary(Path(args.dictionary))
    if args.require_complete:
        ids = [str(r.get('factor_id') or '').strip() for r in records]
        if not ids or not all(ids) or len(ids)!=len(set(ids)) or 'calc_expr' not in records[0]:
            parser.error('字典为空、主键缺失/重复或缺少 calc_expr 列')
    ctx = load_reference(args.panel, args.benchmark or None) if args.panel else None
    result = sync(
        records,
        out_dir=Path(args.out),
        state_path=Path(args.state) if args.state else None,
        teacher_repo=Path(args.teacher_repo).expanduser() if args.teacher_repo else None,
        ctx=ctx,
        full=args.full,
        verify=not args.no_verify,
        export_dir=Path(args.export) if args.export else None,
    )
    payload = result.as_json()
    gaps = json.loads((Path(args.out)/'compile_gaps.json').read_text(encoding='utf-8'))
    payload['uncompiled_formulas'] = len(gaps)
    payload['unresolved_operators'] = sorted({op for row in gaps for op in row['missing_ops']})
    payload['compiled_total'] = sum(row['status'].startswith('COMPILED') for row in result.rows)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if args.require_complete and gaps:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
