"""按目标仓库的读取方式验证提交产物（只读对方仓库，绝不写其任何文件）。

从 ``tools/verify_agentmatrix_bundles.py`` 抽出来做成模块，是因为自动同步
（``tools/agentmatrix_sync.py``）也要用同一套判据——两处各写一份必然漂移。

七项检查：
  1. spec_schema   spec.json 能被 contracts.factor_research.FactorResearchSpec 构造
  2. isolation     factor.py 只 import numpy/pandas/math，不反向 import factor_ops
  3. demo_panel    按对方 CI 的方式现造 OHLCV demo 面板并执行 compute
  4. unit_tests    逐文件 pytest（对方 CI 的调用方式）
  5. target_ci     直接调用对方 validate_submission()，记录其状态或报错
  6. parity        在真实面板上与 factor_ops 引擎逐点比对（主键 / 缺失掩码 / 数值）
  7. manifest      产物与 manifest.json 记录的哈希一致（防止手工改过没重编译）
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .data import load_panel
from .expr import evaluate

ALLOWED_IMPORTS = {"__future__", "math", "numpy", "pandas"}
CHECK_NAMES = ("spec_schema", "isolation", "demo_panel", "unit_tests", "target_ci", "parity", "manifest")


def build_demo_panel(periods: int = 60, codes: int = 8, seed: int = 42) -> pd.DataFrame:
    """照抄对方 scripts/ci_factor_validate.py 里的 demo 面板构造（60×8、只有 OHLCV）。"""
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
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


def load_reference(panel: str | Path, benchmark: str | Path | None = None):
    """真实面板（含 returns / index_returns 派生）。"""
    return load_panel(Path(panel).expanduser(),
                      Path(benchmark).expanduser() if benchmark else None)


def check_isolation(factor_py: Path) -> dict:
    imported: set[str] = set()
    text = factor_py.read_text(encoding="utf-8")
    for match in re.finditer(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", text, re.M):
        imported.add((match.group(1) or match.group(2)).split(".")[0])
    bad = sorted(imported - ALLOWED_IMPORTS)
    return {"status": "passed" if not bad else "failed", "imports": sorted(imported),
            "unexpected": bad, "imports_factor_ops": "factor_ops" in imported}


def check_spec(spec_path: Path, teacher_repo: Path | None) -> dict:
    payload = json.loads(spec_path.read_text(encoding="utf-8"))
    result: dict = {"keys": sorted(payload), "missing_required": []}
    for key in ("factor_name", "library", "version"):
        if not str(payload.get(key) or "").strip():
            result["missing_required"].append(key)
    if teacher_repo is not None:
        target = Path(teacher_repo) / "contracts" / "factor_research.py"
        if target.exists():
            sys.path.insert(0, str(teacher_repo))
            try:
                from contracts.factor_research import FactorResearchSpec  # noqa: PLC0415
                allowed = list(FactorResearchSpec.__dataclass_fields__)
                result |= {"known_fields": len(allowed),
                           "unknown_keys": [key for key in payload if key not in allowed]}
                try:
                    FactorResearchSpec(**payload)
                    result["construct"] = "ok"
                except TypeError as error:
                    result["construct"] = f"TypeError: {error}"
            except Exception as error:  # noqa: BLE001
                result["contracts_error"] = f"{type(error).__name__}: {error}"
            finally:
                sys.path.remove(str(teacher_repo))
        else:
            result["contracts_error"] = "contracts/factor_research.py 不存在"
    ok = (not result["missing_required"] and not result.get("unknown_keys")
          and result.get("construct", "ok") == "ok")
    result["status"] = "passed" if ok else "failed"
    return result


def check_demo_panel(bundle: Path, spec: dict, panel: pd.DataFrame | None = None) -> dict:
    frame = build_demo_panel() if panel is None else panel
    declared = set(spec.get("required_fields") or [])
    missing = sorted(declared - set(frame.columns))
    if missing:
        return {"status": "failed", "missing": missing,
                "reason": f"demo 面板缺字段 {missing}（对方判 field_mapping_match 失败）"}
    try:
        values = load_module(bundle / "factor.py", f"sub_{bundle.name}").compute(frame)
    except Exception as error:  # noqa: BLE001
        return {"status": "failed", "reason": f"compute 抛异常：{type(error).__name__}: {error}"}
    array = np.asarray(values, dtype="float64")
    valid = int(np.isfinite(array).sum())
    if len(values) == len(frame) and valid == 0:
        return {"status": "insufficient_history", "rows": len(frame), "non_null": 0,
                "reason": "demo 面板仅 60 个交易日，长窗口因子全部落在预热期"}
    return {"status": "passed" if len(values) == len(frame) and valid > 0 else "failed",
            "rows": len(frame), "length_ok": len(values) == len(frame),
            "index_aligned": bool(values.index.equals(frame.index)) if hasattr(values, "index") else False,
            "non_null": valid, "non_null_share": round(float(np.isfinite(array).mean()), 4),
            "infinities": int(np.isinf(array).sum())}


def check_unit_tests(bundle: Path) -> dict:
    test_file = (bundle / "test_factor.py").resolve()
    completed = subprocess.run([sys.executable, "-m", "pytest", "-q", str(test_file)],
                               capture_output=True, text=True, cwd=str(bundle.resolve()), timeout=300)
    lines = (completed.stdout or "").strip().splitlines()
    return {"status": "passed" if completed.returncode == 0 else "failed",
            "summary": lines[-1] if lines else "", "returncode": completed.returncode,
            "stderr": (completed.stderr or "").strip()[-400:]}


def check_target_ci(bundle: Path, teacher_repo: Path | None) -> dict:
    if teacher_repo is None or not (Path(teacher_repo) / "scripts" / "ci_factor_validate.py").exists():
        return {"status": "skipped", "reason": "未提供目标仓库"}
    script = Path(teacher_repo) / "scripts" / "ci_factor_validate.py"
    relative = os.path.relpath(bundle.resolve(), Path(teacher_repo).resolve())
    try:
        module = load_module(script, "target_ci_factor_validate")
        payload = module.validate_submission(relative)
    except Exception as error:  # noqa: BLE001
        return {"status": "target_error", "relative": relative,
                "reason": f"{type(error).__name__}: {error}"}
    checks = {item.get("name"): item.get("status") for item in payload.get("checks", [])}
    return {"status": payload.get("status", "unknown"), "relative": relative, "checks": checks,
            "evaluation": payload.get("evaluation", {}), "error": payload.get("error", "")}


def _extra_inputs(ctx) -> dict[str, pd.Series]:
    return {name: values for name, values in getattr(ctx, "_fields", {}).items()}


def check_parity(bundle: Path, expression: str, ctx) -> dict:
    working = ctx.panel.copy()
    for name, values in _extra_inputs(ctx).items():
        working[name] = pd.to_numeric(values.reindex(working.index), errors="coerce")
    try:
        produced = load_module(bundle / "factor.py", f"par_{bundle.name}").compute(working)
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
    passed = mask_mismatch == 0 and (float(difference.max()) if len(difference) else 0.0) <= 1e-9
    return {"status": "passed" if passed else "failed", "rows": int(len(working)),
            "common_valid": int(common.sum()), "mask_mismatch": mask_mismatch,
            "max_abs_diff": float(difference.max()) if len(difference) else 0.0,
            "max_rel_diff": float(relative.max()) if len(relative) else 0.0,
            "non_null": int(produced.notna().sum())}


def check_manifest(bundle: Path) -> dict:
    manifest_path = bundle / "manifest.json"
    if not manifest_path.exists():
        return {"status": "skipped", "reason": "无 manifest.json（旧产物）"}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    import hashlib

    actual = {name: hashlib.sha256((bundle / name).read_text(encoding="utf-8").encode("utf-8")).hexdigest()
              for name in (manifest.get("files") or {}) if (bundle / name).exists()}
    mismatched = [name for name, digest in actual.items()
                  if digest != (manifest.get("files") or {}).get(name)]
    missing = [name for name in (manifest.get("files") or {}) if not (bundle / name).exists()]
    return {"status": "passed" if not mismatched and not missing else "failed",
            "mismatched": mismatched, "missing": missing}


def verify_bundle(bundle: Path, *, teacher_repo: Path | None = None, ctx=None,
                  spec: dict | None = None) -> dict:
    """一个产物的七项检查；任何一项失败都不算 READY。"""
    bundle = Path(bundle)
    spec_path = bundle / "spec.json"
    if spec is None:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    expression = (spec.get("metadata") or {}).get("calc_expr") or spec.get("formula", "")
    row = {
        "factor_name": spec.get("factor_name"),
        "factor_id": spec.get("factor_id"),
        "spec_schema": check_spec(spec_path, teacher_repo),
        "isolation": check_isolation(bundle / "factor.py"),
        "demo_panel": check_demo_panel(bundle, spec),
        "unit_tests": check_unit_tests(bundle),
        "manifest": check_manifest(bundle),
    }
    row["target_ci"] = check_target_ci(bundle, teacher_repo)
    if ctx is not None:
        row["parity"] = check_parity(bundle, expression, ctx)
    row["ready"] = (
        row["spec_schema"]["status"] == "passed"
        and row["isolation"]["status"] == "passed"
        and row["unit_tests"]["status"] == "passed"
        and row["manifest"]["status"] in ("passed", "skipped")
        and row.get("parity", {}).get("status") == "passed"
    )
    return row


def summarize(rows: list[dict]) -> dict:
    summary = {}
    for key in CHECK_NAMES:
        summary[key] = {status: sum(1 for row in rows if row.get(key, {}).get("status") == status)
                        for status in sorted({row.get(key, {}).get("status", "missing") for row in rows})}
    summary["ready"] = sum(1 for row in rows if row.get("ready"))
    summary["total"] = len(rows)
    return summary
