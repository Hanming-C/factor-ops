"""同源验证：用目标仓库自己的代码判断我们的产物。

三件事分开做，不能互相替代：

1. ``check_compute``——导入 ``factor.py``，用目标算子在目标 demo 面板上算一遍。
   证明"文件在目标环境里能跑"，不证明数值对。
2. ``check_parity``——同一条公式，目标算子 vs 本库引擎，在**同一块面板**上逐点比。
   证明"两套实现同口径"。出现分歧就报位置与量级，不靠容差掩盖。
3. ``run_upstream_validator``——调用上游 ``scripts/ci_factor_validate.py`` 的
   ``validate_submission``，拿到它自己的 checks 与评估指标。这是最终判据。
"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

from . import upstream
from .expr import clean, evaluate
from .panel import Context

TOLERANCE = {"rtol": 1e-8, "atol": 1e-12}


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_compute(bundle_dir: str | Path, panel=None) -> dict:
    """在目标 demo 面板上执行提交文件里的 compute(panel)。"""
    bundle = Path(bundle_dir)
    factor = bundle / "factor.py"
    if not factor.is_file():
        return {"check": "compute", "status": "failed", "reason": "缺 factor.py"}
    if str(upstream.locate()) not in sys.path:
        sys.path.insert(0, str(upstream.locate()))
    frame = upstream.demo_panel() if panel is None else panel
    required = _required_fields(bundle)
    missing = [name for name in required if name not in frame.columns]
    if missing:
        # 目标 demo 面板是 OHLCV+换手率；基本面/分析师列不在其中，这是“等数据”，
        # 不是文件写错。目标验证器在这个位置也会报 field_mapping_match failed。
        return {"check": "compute", "status": "blocked_data", "missing": missing,
                "reason": "目标 demo 面板没有这些列：" + ", ".join(missing)}
    try:
        module = _load_module(factor, f"native_{bundle.name}")
        values = module.compute(frame)
    except Exception as exc:  # 目标环境里跑不起来就是失败，不做兜底
        return {"check": "compute", "status": "failed", "reason": f"{type(exc).__name__}: {exc}"}
    non_null = int(values.notna().sum())
    return {
        "check": "compute",
        "status": "passed" if non_null else "failed",
        "non_null": non_null,
        "rows": int(len(values)),
        "coverage": round(non_null / max(len(values), 1), 6),
        "reason": "" if non_null else "全部缺失：窗口/字段口径需要复核",
    }


def with_engine_aliases(frame):
    """给本库引擎补齐它惯用的列名，只做列别名/派生，不改任何数值口径。"""
    frame = frame.copy()
    if "returns" not in frame and "close" in frame:
        ordered = frame.sort_values(["code", "date"], kind="mergesort")
        frame["returns"] = ordered.groupby("code", sort=False)["close"].pct_change().reindex(frame.index)
    if "vwap" not in frame and {"amount", "volume"} <= set(frame.columns):
        frame["vwap"] = frame["amount"] / frame["volume"].replace(0, float("nan"))
    for alias, source in (("turn", "turnover_rate"), ("amount", "total_turnover"),
                          ("float_shares", "circulation_a")):
        if alias not in frame and source in frame:
            frame[alias] = frame[source]
    return frame


def _required_fields(bundle: Path) -> list[str]:
    import json as _json

    spec = bundle / "spec.json"
    if not spec.is_file():
        return []
    try:
        return list(_json.loads(spec.read_text(encoding="utf-8")).get("required_fields") or [])
    except Exception:
        return []


def check_parity(bundle_dir: str | Path, expression: str, panel=None) -> dict:
    """目标算子与本地引擎逐点比对；缺输入就明说，不当作通过。"""
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415

    bundle = Path(bundle_dir)
    frame = upstream.demo_panel() if panel is None else panel.copy()
    if str(upstream.locate()) not in sys.path:
        sys.path.insert(0, str(upstream.locate()))
    try:
        native = _load_module(bundle / "factor.py", f"parity_{bundle.name}").compute(frame)
    except Exception as exc:
        return {"check": "parity", "status": "failed", "reason": f"目标端执行失败：{exc}"}
    try:
        local = pd.Series(evaluate(clean(expression), Context(with_engine_aliases(frame))), index=frame.index)
    except Exception as exc:
        return {"check": "parity", "status": "skipped",
                "reason": f"本库引擎不支持该表达式：{type(exc).__name__}: {exc}"}

    native = pd.Series(native, index=frame.index, dtype=float)
    mask_native = native.notna().to_numpy()
    mask_local = local.notna().to_numpy()
    both = mask_native & mask_local
    mask_mismatch = int((mask_native != mask_local).sum())
    if not both.any():
        reason = ("窗口超过目标 demo 面板长度（320 个交易日），面板上取不到有效点"
                  if int(mask_native.sum()) == 0 and int(mask_local.sum()) == 0
                  else "没有共同有效点，无法比对")
        return {"check": "parity", "status": "blocked_window" if "320" in reason else "failed",
                "mask_mismatch": mask_mismatch, "reason": reason}
    a = native.to_numpy(dtype=float)[both]
    b = local.to_numpy(dtype=float)[both]
    drift = np.abs(a - b)
    scale = np.maximum(np.abs(a), np.abs(b))
    relative = np.where(scale > 0, drift / np.where(scale > 0, scale, 1), drift)
    value_ok = bool(np.all(relative <= TOLERANCE["rtol"] + TOLERANCE["atol"]))
    mask_ok = mask_mismatch == 0
    if value_ok and mask_ok:
        status = "passed"
    elif value_ok:
        status = "mismatch_mask"  # 数值一致，只在“哪几行有值”上有分歧
    else:
        status = "mismatch_value"
    worst = int(np.argmax(relative))
    return {
        "check": "parity",
        "status": status,
        "common_points": int(both.sum()),
        "mask_mismatch": mask_mismatch,
        "max_abs_diff": float(drift.max()),
        "max_rel_diff": float(relative.max()),
        "worst_row": int(np.flatnonzero(both)[worst]) if len(relative) else None,
        "mask_only": bool(value_ok and not mask_ok),
        "mask_rows": int(mask_mismatch),
        "reason": "" if status == "passed" else (
            "数值一致但有效点位置不同（缺失处理口径不同）" if status == "mismatch_mask"
            else "两套实现数值不一致"),
    }


def run_upstream_validator(bundle_dir: str | Path) -> dict:
    """调用上游 validate_submission 本体（含它的评估指标）。"""
    bundle = Path(bundle_dir).resolve()
    root = upstream.locate()
    script = root / "scripts" / "ci_factor_validate.py"
    if not script.is_file():
        return {"check": "upstream_validator", "status": "failed",
                "reason": f"上游没有 {script}"}
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "submissions" / bundle.name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(bundle, target_is_directory=True)
        try:
            module = _load_module(script, "upstream_ci_factor_validate")
            module.REPO_ROOT = Path(tmp)  # 只把查找根指向我们的临时目录
            payload = module.validate_submission(f"submissions/{bundle.name}")
        except Exception as exc:
            return {"check": "upstream_validator", "status": "failed",
                    "reason": f"{type(exc).__name__}: {exc}"}
    return {
        "check": "upstream_validator",
        "status": payload.get("status", "failed"),
        "checks": payload.get("checks", []),
        "evaluation": payload.get("evaluation", {}),
        "reason": payload.get("error", ""),
    }


def verify_bundle(bundle_dir: str | Path, expression: str, *, upstream_validator: bool = True) -> dict:
    """一次跑齐三项，返回可直接落进报告的条目。"""
    compute = check_compute(bundle_dir)
    payload = {"compute": compute,
               "parity": ({"check": "parity", "status": "blocked_data", "reason": compute["reason"]}
                          if compute["status"] == "blocked_data"
                          else check_parity(bundle_dir, expression))}
    if payload["compute"]["status"] == "blocked_data":
        payload["status"] = "blocked_data"
        return payload
    if upstream_validator:
        payload["upstream_validator"] = run_upstream_validator(bundle_dir)
    if payload["parity"]["status"] == "blocked_window":
        payload["status"] = "blocked_window"
    elif payload["compute"]["status"] != "passed":
        payload["status"] = "failed"
    elif payload["parity"]["status"] == "skipped":
        payload["status"] = "unverified"
    elif payload["parity"]["status"] != "passed":
        payload["status"] = "mismatch"
    elif upstream_validator and payload["upstream_validator"]["status"] != "passed":
        payload["status"] = "failed"
    else:
        payload["status"] = "passed"
    return payload


def fingerprint(path: str | Path) -> str:
    import hashlib

    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def summarize(entries: list[dict]) -> dict:
    """报告的汇总：只统计真的跑过的东西。"""
    total = len(entries)
    passed = sum(1 for item in entries if item["status"] == "passed")
    gaps: dict[str, list[str]] = {}
    for item in entries:
        for name in item.get("missing", []):
            gaps.setdefault(name, []).append(item["factor_id"])
    return {
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "gaps": {name: sorted(ids) for name, ids in sorted(gaps.items())},
    }


if __name__ == "__main__":  # pragma: no cover
    print(json.dumps(upstream.status(), ensure_ascii=False, indent=2))
