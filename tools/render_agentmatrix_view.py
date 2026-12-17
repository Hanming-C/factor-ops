#!/usr/bin/env python3
"""把「编译成对方标准格式」这件事渲染成一页对照视图（自包含 HTML）。

左栏：我们库里原来的写法（一行表达式）
中栏：编译器做了什么（字段落底、参数展开、目标契约、判定与待办归属）
右栏：对方读到的样子（spec.json + factor.py 的 compute）+ 七项验证结论

渲染实现在 `factor_ops.target_view`，与编译器/验证共用一份状态，不手工精修。

用法：
    python3 tools/render_agentmatrix_view.py \
        --dictionary ~/Desktop/quant_research/site/factor-db/data/dictionary.csv \
        --bundles build/agentmatrix_bundles \
        --out build/agentmatrix_bundles/view.html
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from factor_ops.target_view import render_view  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dictionary", required=True)
    parser.add_argument("--bundles", default=str(ROOT / "build" / "agentmatrix_bundles"))
    parser.add_argument("--out", default="")
    parser.add_argument("--back-url", default="", help="发布到站点时给一个「返回」链接，例如 ../index.html")
    parser.add_argument("--native-report", default="", help="tools/native_sync.py 产出的 native_report.json")
    parser.add_argument("--patch-summary", default="", help="tools/verify_operator_patch.py 存下的 summary.json")
    args = parser.parse_args()
    result = render_view(Path(args.dictionary), Path(args.bundles),
                         Path(args.out) if args.out else None,
                         back_url=args.back_url or None,
                         native_report=args.native_report or None,
                         patch_summary=args.patch_summary or None)
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
