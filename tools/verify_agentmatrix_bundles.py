#!/usr/bin/env python3
"""按目标仓库的读取方式验证编译器产物（只读对方仓库，不写其任何文件）。

七个检查，逐条落结果：
  1. spec_schema         spec.json 能被 contracts.factor_research.FactorResearchSpec 接受
  2. isolation           factor.py 自包含（只 import numpy/pandas/math），不反向 import factor_ops
  3. demo_panel         按 ci_factor_validate 的方式现造 OHLCV demo 面板并执行 compute
  4. required_fields     声明的字段都在 demo 面板里（对方的 field_mapping_match 判据）
  5. unit_tests          逐文件 pytest 跑生成的 test_factor.py（对方 CI 的调用方式）
  6. target_ci           直接调用对方的 validate_submission()（记录其状态或报错）
  7. parity              在我们的真实面板上与 factor_ops 引擎逐点比对（主键/缺失/数值全量）

用法：
    python3 tools/verify_agentmatrix_bundles.py \
        --bundles build/agentmatrix_bundles \
        --teacher-repo ~/Desktop/agentmatrix-research \
        --panel ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_ohlc.parquet \
        --benchmark ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_index_daily.parquet
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from factor_ops.data import load_panel  # noqa: E402
from factor_ops.expr import evaluate  # noqa: E402

ALLOWED_IMPORTS = {"__future__", "math", "numpy", "pandas"}


def build_demo_panel(periods: int = 60, codes: int = 8, seed: int = 42) -> pd.DataFrame:
    """照抄 scripts/ci_factor_validate.validate_submission 里的 demo 面板构造。"""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2021-01-01", periods=periods, freq="B")
    records = []
    for code_idx in range(codes):
        code = f"stock_{code_idx + 1:03d}"
        close = 12 + code_idx * 2.5
        for date in dates:
            shock = rng.normal(0.0006 * (code_idx + 1), 0.015)
            close = max(close * (1 + shock), 1.0)
            records.append({
                "date": date, "code": code,
                "open": max(close * (1 + rng.normal(0, 0.004)), 0.5),
                "high": max(close * (1 + abs(rng.normal(0, 0.01))), close),
                "low": min(close * (1 - abs(rng.normal(0, 0.01))), close),
                "close": close,
                "volume": int(rng.integers(500_000, 5_000_000)),
                "amount": int(rng.integers(5_000_000, 50_000_000)),
            })
    return pd.DataFrame(records)


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_isolation(factor_py: Path) -> dict:
    text = factor_py.read_text(encoding="utf-8")
    imported = set()
    for match in re.finditer(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", text, re.M):
        module = match.group(1) or match.group(2)
        imported.add(module.split(".")[0])
    bad = sorted(imported - ALLOWED_IMPORTS)
    return {
        "status": "passed" if not bad else "failed",
        "imports": sorted(imported),
        "unexpected": bad,
        "imports_factor_ops": "factor_ops" in imported,
    }


def check_spec(spec_path: Path, teacher_repo: Path | None) -> dict:
    payload = json.loads(spec_path.read_text(encoding="utf-8"))
    result: dict = {"keys": sorted(payload), "missing_required": []}
    for key in ("factor_name", "library", "version"):
        if not str(payload.get(key) or "").strip():
            result["missing_required"].append(key)
    if teacher_repo is not None:
        target = teacher_repo / "contracts" / "factor_research.py"
        if target.exists():
            sys.path.insert(0, str(teacher_repo))
            try:
                from contracts.factor_research import FactorResearchSpec  # noqa: PLC0415
                allowed = list(FactorResearchSpec.__dataclass_fields__)
                unknown = [key for key in payload if key not in allowed]
                required = [name for name, info in FactorResearchSpec.__dataclass_fields__.items()
                            if info.default is info.default_factory  # type: ignore[comparison-overlap]
                            and info.default is not None]
                try:
                    FactorResearchSpec(**payload)
                    construct = "ok"
                except TypeError as error:
                    construct = f"TypeError: {error}"
                result |= {"known_fields": len(allowed), "unknown_keys": unknown,
                           "construct": construct, "since_required": required}
            except Exception as error:  # noqa: BLE001
                result |= {"contracts_error": f"{type(error).__name__}: {error}"}
            finally:
                sys.path.remove(str(teacher_repo))
        else:
            result |= {"contracts_error": "contracts/factor_research.py 不存在"}
    ok = not result["missing_required"] and not result.get("unknown_keys") and \
        result.get("construct", "ok") == "ok"
    result["status"] = "passed" if ok else "failed"
    return result


def check_demo_panel(bundle: Path, spec: dict) -> dict:
    panel = build_demo_panel()
    declared = set(spec.get("required_fields") or [])
    missing = sorted(declared - set(panel.columns))
    if missing:
        return {"status": "failed", "reason": f"demo 面板缺字段 {missing}（对方会判 field_mapping_match 失败）",
                "missing": missing}
    module = load_module(bundle / "factor.py", f"sub_{bundle.name}")
    try:
        values = module.compute(panel)
    except Exception as error:  # noqa: BLE001
        return {"status": "failed", "reason": f"compute 抛异常：{type(error).__name__}: {error}"}
    array = np.asarray(values, dtype="float64")
    valid = int(np.isfinite(array).sum())
    if len(values) == len(panel) and valid == 0:
        return {"status": "insufficient_history", "reason": "demo 面板仅 60 个交易日，长窗口因子全部落在预热期",
                "rows": len(panel), "non_null": 0}
    return {
        "status": "passed" if len(values) == len(panel) and valid > 0 else "failed",
        "rows": len(panel),
        "length_ok": len(values) == len(panel),
        "index_aligned": bool(values.index.equals(panel.index)) if hasattr(values, "index") else False,
        "non_null": int(np.isfinite(array).sum()),
        "non_null_share": round(float(np.isfinite(array).mean()), 4),
        "infinities": int(np.isinf(array).sum()),
    }


def check_unit_tests(bundle: Path) -> dict:
    test_file = bundle / "test_factor.py"
    completed = subprocess.run([sys.executable, "-m", "pytest", "-q", str(test_file.resolve())],
                               capture_output=True, text=True, cwd=str(bundle.resolve()), timeout=300)
    tail = (completed.stdout or "").strip().splitlines()
    return {
        "status": "passed" if completed.returncode == 0 else "failed",
        "summary": tail[-1] if tail else "",
        "returncode": completed.returncode,
        "stderr": (completed.stderr or "").strip()[-400:],
    }


def check_target_ci(bundle: Path, teacher_repo: Path | None) -> dict:
    if teacher_repo is None or not (teacher_repo / "scripts" / "ci_factor_validate.py").exists():
        return {"status": "skipped", "reason": "未提供目标仓库"}
    script = teacher_repo / "scripts" / "ci_factor_validate.py"
    relative = os.path.relpath(bundle.resolve(), teacher_repo.resolve())
    module = load_module(script, "target_ci_factor_validate")
    try:
        payload = module.validate_submission(relative)
    except Exception as error:  # noqa: BLE001
        return {"status": "target_error", "relative": relative,
                "reason": f"{type(error).__name__}: {error}"}
    checks = {item.get("name"): item.get("status") for item in payload.get("checks", [])}
    return {"status": payload.get("status", "unknown"), "relative": relative,
            "checks": checks, "evaluation": payload.get("evaluation", {}),
            "error": payload.get("error", "")}


def check_parity(bundle: Path, expression: str, ctx) -> dict:
    working = ctx.panel.copy()
    for name, values in getattr(ctx, "_fields", {}).items():
        working[name] = pd.to_numeric(values.reindex(working.index), errors="coerce")
    module = load_module(bundle / "factor.py", f"par_{bundle.name}")
    try:
        produced = module.compute(working)
        reference = evaluate(expression, ctx)
    except Exception as error:  # noqa: BLE001
        return {"status": "failed", "reason": f"{type(error).__name__}: {error}"}
    produced = pd.Series(np.asarray(produced, dtype="float64"), index=working.index)
    reference = pd.Series(np.asarray(reference, dtype="float64"), index=ctx.panel.index)
    mask_mismatch = int((produced.isna() != reference.isna()).sum())
    common = produced.notna() & reference.notna()
    difference = (produced[common] - reference[common]).abs()
    denominator = reference[common].abs().clip(lower=1e-12)
    relative = (difference / denominator).fillna(0.0)
    return {
        "status": "passed" if mask_mismatch == 0 and (difference.max() if len(difference) else 0.0) <= 1e-9 else "failed",
        "rows": int(len(working)),
        "common_valid": int(common.sum()),
        "mask_mismatch": mask_mismatch,
        "max_abs_diff": float(difference.max()) if len(difference) else 0.0,
        "max_rel_diff": float(relative.max()) if len(relative) else 0.0,
        "non_null": int(produced.notna().sum()),
    }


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
    ctx = None
    if args.panel:
        ctx = load_panel(Path(args.panel).expanduser(),
                         Path(args.benchmark).expanduser() if args.benchmark else None)

    report = {"bundles": str(bundles_dir.resolve()), "teacher_repo": str(teacher_repo) if teacher_repo else "",
              "panel": args.panel, "rows": []}
    for bundle in sorted(path for path in bundles_dir.iterdir() if path.is_dir()):
        spec_path = bundle / "spec.json"
        if not spec_path.exists():
            continue
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        expression = (spec.get("metadata") or {}).get("calc_expr") or spec.get("formula", "")
        row = {
            "factor_name": spec.get("factor_name"),
            "factor_id": spec.get("factor_id"),
            "spec_schema": check_spec(spec_path, teacher_repo),
            "isolation": check_isolation(bundle / "factor.py"),
            "demo_panel": check_demo_panel(bundle, spec),
            "unit_tests": check_unit_tests(bundle),
        }
        row["target_ci"] = check_target_ci(bundle, teacher_repo)
        if ctx is not None:
            row["parity"] = check_parity(bundle, expression, ctx)
        report["rows"].append(row)
        print(f"{row['factor_name']:>16}  spec={row['spec_schema']['status']:6} "
              f"iso={row['isolation']['status']:6} demo={row['demo_panel']['status']:6} "
              f"test={row['unit_tests']['status']:6} ci={row['target_ci']['status']:12} "
              f"parity={row.get('parity', {}).get('status', '-')}", flush=True)

    summary = {}
    for key in ("spec_schema", "isolation", "demo_panel", "unit_tests", "target_ci", "parity"):
        summary[key] = {status: sum(1 for row in report["rows"] if row.get(key, {}).get("status") == status)
                        for status in sorted({row.get(key, {}).get("status", "missing") for row in report["rows"]})}
    report["summary"] = summary
    report["total"] = len(report["rows"])
    out_path = Path(args.out) if args.out else bundles_dir / "verify_report.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"total": report["total"], "summary": summary, "out": str(out_path)},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
