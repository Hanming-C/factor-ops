#!/usr/bin/env python3
"""补丁验收：把算子补丁套到一份**临时拷贝**上，比对补丁前后的编译与验证结果。

不碰子模块工作区：拷贝 → 打补丁 → 通过 FACTOR_OPS_UPSTREAM 指向拷贝跑同步。

    python3 tools/verify_operator_patch.py                  # 全量对比
    python3 tools/verify_operator_patch.py --keep           # 保留临时目录
    python3 tools/verify_operator_patch.py --factors 20     # 只跑前 20 条，快

输出一份 before/after 对照，包括：能进目标词汇的条数、过目标验证器的条数、
每条扩展算子的探测结果、以及仍然缺的算子。
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from factor_ops import upstream  # noqa: E402

PATCH = ROOT / "integrations" / "agentmatrix" / "agentmatrix-operators.patch"
DICTIONARY = Path.home() / "Desktop/quant_research/site/factor-db/data/dictionary.csv"


def run_sync(upstream_root: Path, out: Path, limit: int) -> dict:
    command = [sys.executable, str(ROOT / "tools" / "native_sync.py"),
               "--dictionary", str(DICTIONARY), "--out", str(out)]
    if limit:
        command += ["--limit", str(limit)]
    env = {"PATH": "/usr/bin:/bin", "FACTOR_OPS_UPSTREAM": str(upstream_root),
           "PYTHONPATH": str(ROOT / "src")}
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, env=env)
    summary_path = out / "native_report.json"
    if not summary_path.exists():
        raise SystemExit(f"native_sync 失败：\n{result.stderr[-1200:]}")
    report = json.loads(summary_path.read_text(encoding="utf-8"))
    counts = report["counts"]
    native_states = ("NATIVE_OK", "NATIVE_VERIFIED", "NATIVE_DATA", "NATIVE_DEMO_WINDOW",
                     "NATIVE_UNVERIFIED", "NATIVE_MISMATCH")
    return {
        "counts": counts,
        "with_formula": report["with_formula"],
        "compiled": sum(counts.get(name, 0) for name in native_states),
        "verified": counts.get("NATIVE_VERIFIED", 0),
        "operator_gaps": report["operator_gaps"],
        "extension": report["upstream"].get("extension", {}),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--factors", type=int, default=0, help="只跑前 N 条（调试用）")
    parser.add_argument("--patch", default=str(PATCH))
    parser.add_argument("--save", default="", help="把 before/after 报告与汇总存到该目录，便于随仓库留档")
    args = parser.parse_args()

    patch_path = Path(args.patch)
    if not patch_path.is_file():
        raise SystemExit(f"没有补丁：{patch_path}（先跑 tools/build_operator_patch.py）")

    work = Path(tempfile.mkdtemp(prefix="am-verify-"))
    base_root = upstream.locate()
    try:
        patched = work / "patched"
        shutil.copytree(base_root, patched,
                        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        applied = subprocess.run(["git", "apply", "--check", "-p1", str(patch_path)],
                                 cwd=patched, capture_output=True, text=True)
        if applied.returncode != 0:
            raise SystemExit("补丁套不上：" + applied.stderr.strip())
        subprocess.run(["git", "apply", "-p1", str(patch_path)], cwd=patched, check=True)

        before = run_sync(base_root, work / "out-before", args.factors)
        after = run_sync(patched, work / "out-after", args.factors)

        gained = sorted(set(before["operator_gaps"]) - set(after["operator_gaps"]))
        payload = {
            "patch": str(patch_path),
            "dictionary": str(DICTIONARY),
            "limit": args.factors or "全部",
            "extension_available": sorted(name for name, ok in after["extension"].items() if ok),
            "extension_missing": sorted(name for name, ok in after["extension"].items() if not ok),
            "before": {"compiled": before["compiled"], "verified": before["verified"],
                       "operator_gaps": before["operator_gaps"]},
            "after": {"compiled": after["compiled"], "verified": after["verified"],
                      "operator_gaps": after["operator_gaps"]},
            "gained_factors": gained,
        }
        if args.save:
            target = Path(args.save)
            (target / "before").mkdir(parents=True, exist_ok=True)
            (target / "after").mkdir(parents=True, exist_ok=True)
            for label, folder in (("before", work / "out-before"), ("after", work / "out-after")):
                for name in ("native_report.json", "native_gaps.json"):
                    source = folder / name
                    if source.exists():
                        shutil.copy2(source, target / label / name)
            (target / "summary.json").write_text(
                json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            payload["saved_to"] = str(target)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        if args.keep:
            print("workdir:", work if args.keep else "")
    finally:
        if not args.keep:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
