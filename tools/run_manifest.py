#!/usr/bin/env python3
"""为一次因子计算落一份 run manifest（可复现的最小证据）。

用法：
    python3 tools/run_manifest.py --panel panel.parquet --expression "ts_std(returns, 20)" \
        --price-basis 前复权 [--benchmark index.parquet] [--out runs/manifest.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import factor_ops  # noqa: E402
from factor_ops import evaluate, load_panel  # noqa: E402


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return "unknown"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--panel", required=True)
    parser.add_argument("--benchmark", default=None)
    parser.add_argument("--expression", required=True)
    parser.add_argument("--price-basis", default="未声明")
    parser.add_argument("--out", default="runs/manifest.json")
    args = parser.parse_args()

    panel_path = Path(args.panel)
    context = load_panel(panel_path, args.benchmark)
    values = evaluate(args.expression, context)
    registry = json.loads((ROOT / "registry/registry.json").read_text(encoding="utf-8"))

    manifest = {
        "expression": args.expression,
        "operator_registry_version": registry["version"],
        "operator_params": {"ts_std": {"ddof": 0, "min_periods": "window"}},
        "data_snapshot_sha256": digest(panel_path),
        "benchmark_sha256": digest(Path(args.benchmark)) if args.benchmark else None,
        "universe": int(context.panel["code"].nunique()),
        "span": [str(context.panel["date"].min().date()), str(context.panel["date"].max().date())],
        "rows": int(len(context.panel)),
        "panel_price_basis": args.price_basis,
        "code_commit": git_commit(),
        "factor_ops_version": factor_ops.__version__,
        "computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "result_sha256": hashlib.sha256(values.to_numpy(dtype="float64").tobytes()).hexdigest(),
        "result_nonnull_share": round(float(values.notna().mean()), 6),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
