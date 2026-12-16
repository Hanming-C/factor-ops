#!/usr/bin/env python3
"""按目标仓库的读取方式验证提交产物（只读对方仓库，不写其任何文件）。

判据实现与自动同步共用 `factor_ops.target_verify`，避免两处各写一份导致漂移。
七项检查：spec 契约 / 自包含 / demo 面板 / 逐文件 pytest / 对方 validate_submission /
真实面板逐点一致性 / manifest 哈希。任何一项不过都不算 READY。

用法：
    python3 tools/verify_agentmatrix_bundles.py --bundles build/agentmatrix_bundles \
        --teacher-repo ~/Desktop/agentmatrix-research \
        --panel ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_ohlc.parquet \
        --benchmark ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_index_daily.parquet
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from factor_ops.target_verify import load_reference, summarize, verify_bundle  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundles", default=str(ROOT / "build" / "agentmatrix_bundles"))
    parser.add_argument("--teacher-repo", default="")
    parser.add_argument("--panel", default="")
    parser.add_argument("--benchmark", default="")
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    bundles_dir = Path(args.bundles)
    teacher_repo = Path(args.teacher_repo).expanduser() if args.teacher_repo else None
    ctx = load_reference(args.panel, args.benchmark or None) if args.panel else None

    rows: list[dict] = []
    report = {"bundles": str(bundles_dir.resolve()),
              "teacher_repo": str(teacher_repo) if teacher_repo else "",
              "panel": args.panel, "rows": rows}
    for bundle in sorted(path for path in bundles_dir.iterdir() if path.is_dir()):
        if not (bundle / "spec.json").exists():
            continue
        row = verify_bundle(bundle, teacher_repo=teacher_repo, ctx=ctx)
        rows.append(row)
        print(f"{str(row['factor_name']):>16}  spec={row['spec_schema']['status']:6} "
              f"iso={row['isolation']['status']:6} demo={row['demo_panel']['status']:20} "
              f"test={row['unit_tests']['status']:6} ci={row['target_ci']['status']:12} "
              f"parity={row.get('parity', {}).get('status', '-')}  ready={row['ready']}", flush=True)

    report["summary"] = summarize(rows)
    report["total"] = len(rows)
    out_path = Path(args.out) if args.out else bundles_dir / "verify_report.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"total": report["total"], "summary": report["summary"], "out": str(out_path)},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
