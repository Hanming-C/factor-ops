#!/usr/bin/env python3
"""生成给上游算子库的**加法式**补丁：把缺的算子接进公式词汇表。

做三件事（都只增加、不改既有语义）：

1. 新增 `research_core/factor_lab/operators_ext.py`（来自 `integrations/agentmatrix/operators_ext.py`）；
2. 在 `formula_compiler.py` 的 `_PANEL_OPERATORS` 里登记新算子名 → 新实现；
3. 在编译产物命名空间里绑好这些可调用对象；组内算子按 `INDNEUTRALIZE` 既有的写法取分组列名。

补丁在临时目录里生成（拷贝上游 → 改 → `git diff`），**不触碰** 子模块工作区。

    python3 tools/build_operator_patch.py                 # 生成 patch 并自检能否套用
    python3 tools/build_operator_patch.py --out <path>    # 指定输出路径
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

SOURCE = ROOT / "integrations" / "agentmatrix" / "operators_ext.py"
DEFAULT_OUT = ROOT / "integrations" / "agentmatrix" / "agentmatrix-operators.patch"
TARGET_FILE = "research_core/factor_lab/operators_ext.py"
COMPILER = "research_core/factor_lab/formula_compiler.py"

IMPORT_ANCHOR = "from research_core.factor_lab.operators import (\n"
TABLE_ANCHOR = '''    "CORR":          ("rolling_corr",          2),
    "COV":           ("rolling_cov",           2),
}'''
GROUP_ANCHOR = '''                    elif func_name == "INDNEUTRALIZE":'''
NAMESPACE_ANCHOR = '''    namespace: dict[str, object] = {
        "np": np,
        "pd": pd,'''

NEW_IMPORTS = '''# factor-ops 补齐的算子实现（新增文件，不改既有实现）
from research_core.factor_lab.operators import ts_product
from research_core.factor_lab.operators_ext import (
    cross_sectional_winsorize,
    cross_sectional_zscore,
    group_mean,
    group_median,
    group_rank,
    max2,
    min2,
    multivariate_residual,
    peer_median25,
    regression_residual,
    residual_std,
    ts_count,
    ts_median,
    vector_mean,
    vector_std,
)


'''

NEW_TABLE = '''    "CORR":          ("rolling_corr",          2),
    "COV":           ("rolling_cov",           2),
    # ↓ 由 factor-ops 补齐：目标词汇表原本没有这些名字（语义按 factor-ops 登记口径）
    "TS_MEDIAN":     ("ts_median",              1),
    "TS_COUNT":      ("ts_count",               1),
    "TS_PRODUCT":    ("ts_product",             1),
    "ZSCORE":        ("cross_sectional_zscore",  1),
    "WINSORIZE":     ("cross_sectional_winsorize", 1),
    "VECTOR_STD":    ("vector_std",             1),
    "VECTOR_MEAN":   ("vector_mean",            1),
    "VECMEDIAN25":   ("peer_median25",          1),
    "GROUP_MEAN":    ("group_mean",             1),
    "GROUP_MEDIAN":  ("group_median",           1),
    "GROUP_RANK":    ("group_rank",             1),
    "REGRESID":      ("regression_residual",    2),
    "RESIDUAL_STD":  ("residual_std",           2),
    "MULTIRESID":    ("multivariate_residual",  2),
}'''

NEW_GROUP_BRANCH = '''                    elif func_name in ("GROUP_MEAN", "GROUP_MEDIAN", "GROUP_RANK"):
                        # 第二个参数同样必须是分组列名（与 INDNEUTRALIZE 一致）
                        group_col_name = _extract_field_name(node.args[1])
                        self.statements.append(
                            f"{var} = {py_func}({assign}, \\"{col_name}\\", \\"{group_col_name}\\")"
                        )
                    elif func_name == "INDNEUTRALIZE":'''

NEW_NAMESPACE = '''    namespace: dict[str, object] = {
        "np": np,
        "pd": pd,
        "max2": max2,
        "min2": min2,
        "MAX2": max2,
        "MIN2": min2,
        "ts_median": ts_median,
        "ts_count": ts_count,
        "ts_product": ts_product,
        "cross_sectional_zscore": cross_sectional_zscore,
        "cross_sectional_winsorize": cross_sectional_winsorize,
        "group_mean": group_mean,
        "group_median": group_median,
        "group_rank": group_rank,
        "regression_residual": regression_residual,
        "residual_std": residual_std,
        "multivariate_residual": multivariate_residual,
        "vector_std": vector_std,
        "vector_mean": vector_mean,
        "peer_median25": peer_median25,'''


def replace_once(text: str, anchor: str, replacement: str, label: str) -> str:
    if text.count(anchor) != 1:
        raise SystemExit(f"锚点不唯一（{label}）：出现 {text.count(anchor)} 次。"
                         f"上游 formula_compiler.py 可能改过结构，需要人工确认后再生成补丁。")
    return text.replace(anchor, replacement, 1)


def edit_compiler(text: str) -> str:
    # 新的 import 紧跟原来的 operators import 之后（同名模块、加法式）
    close = text.index(")\n", text.index(IMPORT_ANCHOR)) + len(")\n")
    if "operators_ext" in text:
        raise SystemExit("上游已经引用 operators_ext，补丁重复，请人工确认。")
    text = text[:close] + "\n" + NEW_IMPORTS + text[close:]
    text = replace_once(text, TABLE_ANCHOR, NEW_TABLE, "算子表")
    text = replace_once(text, GROUP_ANCHOR, NEW_GROUP_BRANCH, "组内算子分支")
    text = replace_once(text, NAMESPACE_ANCHOR, NEW_NAMESPACE, "命名空间")
    return text


def copy_tree(source: Path, target: Path) -> None:
    shutil.copytree(source, target,
                    ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--keep", action="store_true", help="保留临时目录，便于人工核对")
    args = parser.parse_args()

    upstream_root = upstream.locate()
    if not SOURCE.is_file():
        raise SystemExit(f"缺 {SOURCE}")

    work = Path(tempfile.mkdtemp(prefix="am-patch-"))
    try:
        copy_tree(upstream_root, work / "repo")
        repo = work / "repo"
        for command in (["git", "init", "-q"], ["git", "add", "-A"],
                        ["git", "-c", "user.name=x", "-c", "user.email=x@x", "commit", "-qm", "base"]):
            subprocess.run(command, cwd=repo, check=True, capture_output=True)

        shutil.copy2(SOURCE, repo / TARGET_FILE)
        compiler = repo / COMPILER
        compiler.write_text(edit_compiler(compiler.read_text(encoding="utf-8")), encoding="utf-8")

        subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
        diff = subprocess.run(["git", "diff", "--cached", "--binary"], cwd=repo,
                              check=True, capture_output=True, text=True).stdout
        patch_path = Path(args.out)
        patch_path.write_text(diff, encoding="utf-8")

        # 自检：补丁能套到一份干净拷贝上，并且套完之后探测全通过
        check = work / "check"
        copy_tree(upstream_root, check)
        applied = subprocess.run(["git", "apply", "--check", "-p1", str(patch_path)],
                                 cwd=check, capture_output=True, text=True)
        stats = {"patch": str(patch_path), "bytes": len(diff),
                 "applies_cleanly": applied.returncode == 0,
                 "stderr": applied.stderr.strip()}
        if applied.returncode == 0:
            subprocess.run(["git", "apply", "-p1", str(patch_path)], cwd=check, check=True)
            probe = subprocess.run(
                [sys.executable, "-c",
                 "import sys, json; sys.path.insert(0, '.'); "
                 "from research_core.factor_lab.formula_compiler import compile_formula; "
                 "import factor_ops.upstream as u; "
                 "print(json.dumps(u.capabilities(), ensure_ascii=False))"],
                cwd=check, capture_output=True, text=True,
                env={"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin",
                     "FACTOR_OPS_UPSTREAM": str(check)})
            stats["probe_ok"] = probe.returncode == 0
            if probe.returncode == 0:
                stats["extension"] = json.loads(probe.stdout)["extension"]
            else:
                stats["probe_stderr"] = probe.stderr[-400:]
        if args.keep:
            stats["workdir"] = str(work)
        else:
            shutil.rmtree(work, ignore_errors=True)
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    except Exception:
        if not args.keep:
            shutil.rmtree(work, ignore_errors=True)
        raise


if __name__ == "__main__":
    main()
