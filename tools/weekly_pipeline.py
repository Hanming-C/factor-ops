#!/usr/bin/env python3
"""每周一条命令跑完整条链：字典 → 编译（自包含 + 原生）→ 目标验证 → 报告 → 发布。

设计边界（与使用者的约定一致）：

* **全流程自动**：从字典到"编译 + 验证 + 报告 + 上站点"不需要人工介入；
* **不做决策**：口径分歧、缺算子的数学定义、模型类记录，一律只**列出并说明**，不擅自决定；
* **不碰目标仓库**：往老师仓库提交永远另行人工处理，本脚本只发布到自己的仓库。

    python3 tools/weekly_pipeline.py                    # 本地全跑，不发布
    python3 tools/weekly_pipeline.py --publish          # 再发布到自己的两个仓库
    python3 tools/weekly_pipeline.py --panel <parquet> --benchmark <parquet>   # 连真面板验证一起跑

退出码非零 = 有阶段失败，输出会说明卡在哪一段。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

DEFAULT_DICTIONARY = Path.home() / "Desktop/quant_research/site/factor-db/data/dictionary.csv"
DEFAULT_STATE = Path.home() / "Desktop/quant_research/pipeline_state.json"
DEFAULT_SITE_REPO = Path.home() / "Desktop/factor-catalog-publish"
SITE_REMOTE = "git@github.com:Hanming-C/factor-catalog.git"
OPS_REMOTE = "git@github.com:Hanming-C/factor-ops.git"


class StageFailed(RuntimeError):
    def __init__(self, stage: str, detail: str):
        super().__init__(f"[{stage}] {detail}")
        self.stage = stage
        self.detail = detail


def run(command: list[str], stage: str, *, cwd: Path | None = None,
        env: dict[str, str] | None = None) -> str:
    environment = {**os.environ, **(env or {})}
    result = subprocess.run(command, cwd=str(cwd or ROOT), capture_output=True, text=True,
                            env=environment)
    if result.returncode != 0:
        tail = (result.stderr or result.stdout).strip().splitlines()[-6:]
        raise StageFailed(stage, f"{Path(command[1]).name} 退出码 {result.returncode}：" + " / ".join(tail))
    return result.stdout


def git(command: list[str], stage: str, cwd: Path) -> str:
    return run(["git", *command], stage, cwd=cwd)


def only_timestamp_changes(repo: Path, stage: str) -> bool:
    """只有生成时间戳在变时不算改动——周报里的时间戳不该每周都造一次提交。"""
    diff = git(["diff", "HEAD", "-U0"], stage, repo)
    interesting = [line for line in diff.splitlines()
                   if line[:1] in "+-" and not line.startswith(("+++", "---"))
                   and "generated_at" not in line and "生成于" not in line]
    return bool(diff.strip()) and not interesting


def commit_and_push(repo: Path, message: str, stage: str) -> str:
    git(["add", "-A"], stage, repo)
    if not git(["status", "--porcelain"], stage, repo).strip():
        return "无改动"
    if only_timestamp_changes(repo, stage):
        git(["checkout", "--", "."], stage, repo)
        git(["reset", "-q"], stage, repo)
        return "无改动（只有生成时间戳变化）"
    git(["-c", "user.name=Hanming-C", "-c", "user.email=Hanming-C@users.noreply.github.com",
         "commit", "-qm", message], stage, repo)
    git(["push", "origin", "HEAD"], stage, repo)
    return git(["rev-parse", "--short", "HEAD"], stage, repo).strip()


def fingerprint(record: dict) -> str:
    payload = f"{record.get('factor_id','')}|{record.get('calc_expr','')}|{record.get('name_cn','')}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def snapshot(dictionary: Path) -> dict[str, str]:
    import csv

    with dictionary.open(encoding="utf-8-sig") as handle:
        return {row.get("factor_id", ""): fingerprint(row) for row in csv.DictReader(handle)
                if row.get("factor_id")}


def diff_snapshot(previous: dict, current: dict) -> dict[str, list[str]]:
    added = sorted(set(current) - set(previous))
    removed = sorted(set(previous) - set(current))
    changed = sorted(fid for fid in set(previous) & set(current) if previous[fid] != current[fid])
    return {"added": added, "changed": changed, "removed": removed}


def write_data_needs(report: dict, out_dir: Path) -> dict:
    """把「等数据」的因子汇总成取数清单：按列 + 按因子两份 CSV 加一份 JSON。

    为什么会自动生成：等真实列的因子会随字典变化，清单不能是手抄的一次性文档。
    """
    import csv as _csv

    from factor_ops.fields import FIELD_CONTRACT

    waiting = [item for item in report.get("entries", [])
               if item["status"] in ("NATIVE_DATA", "NATIVE_DEMO_WINDOW")]
    by_field: dict[str, list[str]] = {}
    for item in waiting:
        for name in item["required_fields"]:
            by_field.setdefault(name, []).append(item["factor_id"])

    payload = {
        "waiting": len(waiting),
        "field_count": len(by_field),
        "fields": {name: {"contract": FIELD_CONTRACT.get(name, {}), "factors": sorted(ids)}
                   for name, ids in sorted(by_field.items())},
        "without_contract": sorted(name for name in by_field if name not in FIELD_CONTRACT),
        "factors": [{"factor_id": item["factor_id"], "formula": item["native_formula"],
                     "fields": item["required_fields"], "reason": item.get("reason", "")}
                    for item in waiting],
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "data_needs.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (out_dir / "data_needs_by_column.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = _csv.writer(handle)
        writer.writerow(["列名", "单位", "轴", "口径", "缺失时禁止", "涉及因子数", "涉及因子"])
        for name, item in payload["fields"].items():
            contract = item["contract"]
            writer.writerow([name, contract.get("unit", ""), contract.get("axis", ""),
                             contract.get("basis", ""), contract.get("blocked_if", ""),
                             len(item["factors"]), " / ".join(item["factors"])])
    with (out_dir / "data_needs_by_factor.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = _csv.writer(handle)
        writer.writerow(["因子ID", "目标公式", "需要的列数", "需要的列", "当前状态说明"])
        for item in payload["factors"]:
            writer.writerow([item["factor_id"], item["formula"], len(item["fields"]),
                             " / ".join(item["fields"]), item["reason"]])
    return {"waiting": len(waiting), "fields": len(by_field),
            "without_contract": payload["without_contract"]}


def load_records(dictionary: Path) -> dict[str, dict]:
    import csv

    with dictionary.open(encoding="utf-8-sig") as handle:
        return {row.get("factor_id", ""): row for row in csv.DictReader(handle) if row.get("factor_id")}


def with_patch_environment(work: Path) -> Path:
    """把算子补丁套到上游的一份临时拷贝上：子模块保持干净，环境可复现、可丢弃。"""
    patch = ROOT / "integrations" / "agentmatrix" / "agentmatrix-operators.patch"
    if not patch.is_file():
        raise StageFailed("含补丁环境", "没有算子补丁（先跑 tools/build_operator_patch.py）")
    from factor_ops import upstream as upstream_module  # 延迟导入：先给出行内错误

    target = work / "upstream-patched"
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(upstream_module.locate(), target,
                    ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
    run(["git", "init", "-q"], "含补丁环境", cwd=target)
    run(["git", "apply", "-p1", str(patch)], "含补丁环境", cwd=target)
    return target


def gap_detail(mapping: dict, records: dict) -> list[dict]:
    detail = []
    for operator, factor_ids in sorted(mapping.items()):
        detail.append({
            "operator": operator,
            "factor_count": len(factor_ids),
            "factors": factor_ids,
            "sources": [{
                "factor_id": fid,
                "expression": (records.get(fid) or {}).get("calc_expr", ""),
                "definition": ((records.get(fid) or {}).get("definition") or "")[:240],
                "document": ((records.get(fid) or {}).get("link_original")
                             or (records.get(fid) or {}).get("data_source") or ""),
            } for fid in factor_ids],
        })
    return detail


def gap_worklist(base: dict, patched: dict, records: dict) -> dict:
    """算子缺口的处置清单。

    * ``covered_by_patch``：我们的算子补丁已经实现，只等上游合入——不是搁置，是交付排期。
    * ``unresolved``：补丁也盖不住，**必须补进算子库**，周流水线据此报未完成。
    * ``decision_pending``：模型/映射类与未绑定窗口，需要研究侧给口径，不是算子能补的。
    """
    base_gaps = base.get("operator_gaps", {}) or {}
    remaining = patched.get("operator_gaps", {}) or {}
    covered = {name: ids for name, ids in base_gaps.items() if name not in remaining}
    pending = [{
        "factor_id": item["factor_id"],
        "status": item["status"],
        "reason": item.get("reason", ""),
    } for item in patched.get("entries", [])
        if item["status"] in ("BLOCKED_MODEL", "BLOCKED_SYNTAX", "BLOCKED_WINDOW", "BLOCKED_FIELDS")]
    return {
        "covered_by_patch": gap_detail(covered, records),
        "unresolved": gap_detail(remaining, records),
        "decision_pending": pending,
    }


def worklist_markdown(worklist: dict, patched: dict) -> str:
    upstream_info = patched.get("upstream") or {}
    lines = ["# 算子缺口处置清单", "",
             f"上游 commit：`{upstream_info.get('commit', '')[:12]}`"
             f"（基线上游 + 我们的算子补丁"
             + (f"，补丁指纹 `{upstream_info['patch_sha256']}`" if upstream_info.get("patch_sha256") else "")
             + "）", ""]
    unresolved = worklist["unresolved"]
    lines += ["## 一、必须补进算子库（补丁也没盖住）", ""]
    if unresolved:
        for item in unresolved:
            lines.append(f"### `{item['operator']}`（{item['factor_count']} 条因子）")
            for source in item["sources"]:
                lines += [f"- 因子：`{source['factor_id']}`",
                          f"  - 表达式：`{source['expression']}`",
                          f"  - 原文定义：{source['definition'] or '（字典未填 definition）'}",
                          f"  - 出处：{source['document'] or '（字典未填链接）'}"]
            lines.append("")
        lines += ["处置：按原文定义实现 → 登记本库算子 → 加进 "
                  "`integrations/agentmatrix/operators_ext.py` → "
                  "跑 `python3 tools/build_operator_patch.py`、`tools/operator_parity.py` 逐点比对 → 重跑流水线。", ""]
    else:
        lines += ["无。", ""]

    covered = worklist["covered_by_patch"]
    lines += ["## 二、补丁已实现、等上游合入（不算搁置）", ""]
    lines += [f"- `{item['operator']}`：{item['factor_count']} 条因子 "
              f"（{'、'.join(item['factors'])}）" for item in covered] or ["无。"]
    lines += ["", "## 三、需要研究侧给口径（不是算子问题）", ""]
    lines += [f"- `{item['factor_id']}`（{item['status']}）：{item['reason'][:120]}"
              for item in worklist["decision_pending"]] or ["无。"]
    return "\n".join(lines) + "\n"


def summary_text(delta: dict, report: dict, stages: dict, published: dict, needs: dict,
                 patched_report: dict | None = None, unresolved_ops: list[str] | None = None) -> str:
    counts = report.get("counts", {})
    with_formula = report.get("with_formula", 0)
    compiled = report.get("native_compiled", 0)
    verified = report.get("native_verified", 0)
    gaps = report.get("operator_gaps", {})
    lines = [
        f"本周同步：新增 {len(delta['added'])} 条、变更 {len(delta['changed'])} 条、移除 {len(delta['removed'])} 条。",
        f"原生通道：{with_formula} 条有公式 → {compiled} 条进目标词汇、{verified} 条过目标验证器。",
    ]
    if delta["added"]:
        lines.append("新增：" + "、".join(delta["added"][:12]) + ("…" if len(delta["added"]) > 12 else ""))
    if delta["changed"]:
        lines.append("变更：" + "、".join(delta["changed"][:12]) + ("…" if len(delta["changed"]) > 12 else ""))
    if gaps:
        lines.append("目标还没有的算子（可用 tools/build_operator_patch.py 补）："
                     + "、".join(f"{name}×{len(ids)}" for name, ids in sorted(gaps.items())))
    else:
        lines.append("目标算子缺口：无。")
    if patched_report is not None:
        covered = len(gaps) - len(unresolved_ops or [])
        lines.append(f"含算子补丁后：{patched_report.get('native_compiled')} 条进目标词汇、"
                     f"{patched_report.get('native_verified')} 条过目标验证器；"
                     f"补丁已盖住 {covered} 个算子。")
    if unresolved_ops:
        lines.append("❗ 补丁也没盖住的算子（必须补进算子库，不算完成）："
                     + "、".join(unresolved_ops) + "；清单见 reports/native/operator_gap_worklist.md")
    if counts.get("BLOCKED_MODEL"):
        lines.append(f"需模型/映射实现（不是算子问题）：{counts['BLOCKED_MODEL']} 条。")
    if counts.get("NATIVE_DATA"):
        lines.append(f"等真实基本面列的：{counts['NATIVE_DATA']} 条（取数清单：{needs['waiting']} 条、{needs['fields']} 列）。")
    if counts.get("NATIVE_MISMATCH"):
        lines.append(f"两端口径有差异、需要你拍板的：{counts['NATIVE_MISMATCH']} 条。")
    lines.append("发布：" + "；".join(f"{name} → {value}" for name, value in published.items()) if published else "本次未发布。")
    lines.append("各阶段：" + "；".join(f"{name} {value}" for name, value in stages.items()))
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dictionary", default=str(DEFAULT_DICTIONARY))
    parser.add_argument("--state", default=str(DEFAULT_STATE))
    parser.add_argument("--self-bundles", default=str(ROOT / "build" / "agentmatrix_bundles"))
    parser.add_argument("--native-bundles", default=str(ROOT / "build" / "native_bundles"))
    parser.add_argument("--panel", default="")
    parser.add_argument("--benchmark", default="")
    parser.add_argument("--archive-dir", default=str(ROOT / "reports" / "native"),
                        help="结果快照落到哪个目录（默认进仓库的 reports/native）")
    parser.add_argument("--publish", action="store_true", help="发布到自己的仓库（不动目标仓库）")
    parser.add_argument("--site-repo", default=str(DEFAULT_SITE_REPO))
    args = parser.parse_args()

    dictionary = Path(args.dictionary).expanduser()
    state_path = Path(args.state).expanduser()
    stages: dict[str, str] = {}
    published: dict[str, str] = {}

    if not dictionary.is_file():
        raise SystemExit(f"没有字典：{dictionary}")
    try:
        import numpy  # noqa: F401,PLC0415
        import pandas  # noqa: F401,PLC0415
    except ImportError as exc:
        raise SystemExit(f"当前解释器 {sys.executable} 缺依赖：{exc}\n"
                         f"用 weekly_factor_pipeline.sh 启动（它会挑一个装好科学栈的 python3），"
                         f"或设置 FACTOR_PIPELINE_PYTHON。")
    from factor_ops import upstream  # 延迟导入，便于先给出行内错误

    status = upstream.status()
    if not status["available"]:
        raise SystemExit("上游 checkout 不可用：" + status.get("reason", "")
                         + "\n先执行：git submodule update --init --depth 1")

    previous = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    current = snapshot(dictionary)
    delta = diff_snapshot(previous.get("factors", {}), current)

    # 1) 自包含路径（老通道：自带实现的提交三文件）
    command = [sys.executable, str(ROOT / "tools" / "agentmatrix_sync.py"),
               "--dictionary", str(dictionary), "--out", args.self_bundles]
    if args.panel:
        command += ["--panel", args.panel]
        if args.benchmark:
            command += ["--benchmark", args.benchmark]
    else:
        command += ["--no-verify"]
    run(command, "自包含编译")
    stages["自包含编译"] = "完成"

    # 2) 原生路径（降级到目标词汇 + 目标算子执行 + 逐点比对 + 目标验证器）
    run([sys.executable, str(ROOT / "tools" / "native_sync.py"),
         "--dictionary", str(dictionary), "--out", args.native_bundles], "原生编译与验证")
    report = json.loads((Path(args.native_bundles) / "native_report.json").read_text(encoding="utf-8"))
    stages["原生编译与验证"] = f"{report['native_verified']}/{report['with_formula']} 过目标验证器"

    # 2b) 同一份字典再跑一遍「基线上游 + 我们的算子补丁」：这才是"有公式都能跑通"的实际环境
    work = Path(tempfile.mkdtemp(prefix="factor-pipeline-"))
    patched_bundles = work / "native_bundles_patched"
    patched_report = None
    unresolved_ops: list[str] = []
    try:
        patched_root = with_patch_environment(work)
        run([sys.executable, str(ROOT / "tools" / "native_sync.py"),
             "--dictionary", str(dictionary), "--out", str(patched_bundles)],
            "原生编译与验证（含算子补丁）", env={"FACTOR_OPS_UPSTREAM": str(patched_root)})
        patched_report = json.loads(
            (patched_bundles / "native_report.json").read_text(encoding="utf-8"))
        # 补丁环境是临时拷贝（没有提交历史），版本以上游锁定版为准
        if not (patched_report.get("upstream") or {}).get("commit"):
            patched_report.setdefault("upstream", {})["commit"] = status.get("commit", "")
            patched_report["upstream"]["patch_sha256"] = hashlib.sha256(
                (ROOT / "integrations" / "agentmatrix" / "agentmatrix-operators.patch")
                .read_bytes()).hexdigest()[:16]
        unresolved_ops = sorted(patched_report.get("operator_gaps", {}))
        stages["含算子补丁"] = (f"{patched_report['native_verified']}/{patched_report['with_formula']} "
                                f"过目标验证器")
        worklist = gap_worklist(report, patched_report, load_records(dictionary))
        archive_dir = Path(args.archive_dir)
        archive_dir.mkdir(parents=True, exist_ok=True)
        (archive_dir / "operator_gap_worklist.json").write_text(
            json.dumps(worklist, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (archive_dir / "operator_gap_worklist.md").write_text(
            worklist_markdown(worklist, patched_report), encoding="utf-8")
        stages["算子缺口清单"] = (f"补丁已盖 {len(worklist['covered_by_patch'])} 个 / "
                                  f"还需补 {len(worklist['unresolved'])} 个")
    finally:
        shutil.rmtree(work, ignore_errors=True)

    # 3) 对照页
    view = Path(args.self_bundles) / "view.html"
    patch_summary = ROOT / "reports" / "operator-patch" / "summary.json"
    run([sys.executable, str(ROOT / "tools" / "render_agentmatrix_view.py"),
         "--dictionary", str(dictionary), "--bundles", args.self_bundles,
         "--native-report", str(Path(args.native_bundles) / "native_report.json"),
         "--patch-summary", str(patch_summary) if patch_summary.is_file() else "",
         "--out", str(view), "--back-url", "../index.html"], "渲染对照页")
    stages["渲染对照页"] = "完成"

    # 4) 留档（仓库里能直接看结果，不必重跑）
    archive = Path(args.archive_dir)
    archive.mkdir(parents=True, exist_ok=True)
    bytes_written = 0
    for name in ("native_report.json", "native_gaps.json"):
        source = Path(args.native_bundles) / name
        if source.is_file():
            shutil.copy2(source, archive / name)
            bytes_written += source.stat().st_size
    bundles = archive / "bundles"
    shutil.rmtree(bundles, ignore_errors=True)
    bundles.mkdir(parents=True, exist_ok=True)
    for directory in sorted(Path(args.native_bundles).iterdir()):
        if (directory / "test_factor.py").is_file():
            shutil.copytree(directory, bundles / directory.name)
    stages["留档"] = f"{len(list(bundles.iterdir()))} 份产物 / {bytes_written // 1024} KB 报告"

    # 5) 发布（只到自己仓库）
    if args.publish:
        ops = commit_and_push(ROOT, "chore(pipeline): 每周同步快照与对照页", "发布 factor-ops")
        published["factor-ops"] = ops
        site = Path(args.site_repo).expanduser()
        if not site.exists():
            run(["git", "clone", "-q", SITE_REMOTE, str(site)], "发布站点")
        else:
            git(["pull", "--ff-only", "-q"], "发布站点", site)
        (site / "agentmatrix").mkdir(parents=True, exist_ok=True)
        shutil.copy2(view, site / "agentmatrix" / "index.html")
        shutil.copy2(Path(args.native_bundles) / "native_report.json",
                     site / "agentmatrix" / "native_report.json")
        published["factor-catalog"] = commit_and_push(site, "site: 每周同步对照页与原生报告", "发布站点")
        stages["发布"] = "完成"

    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps({
        "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "dictionary": str(dictionary),
        "upstream_commit": status.get("commit", ""),
        "factors": current,
        "last_counts": report.get("counts", {}),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    needs = write_data_needs(report, archive)
    stages["取数清单"] = f"{needs['waiting']} 条 / {needs['fields']} 列"
    summary = summary_text(delta, report, stages, published, needs, patched_report, unresolved_ops)
    (Path(args.native_bundles) / "weekly_summary.txt").write_text(summary + "\n", encoding="utf-8")
    print(json.dumps({"delta": {key: len(value) for key, value in delta.items()},
                      "counts": report.get("counts", {}),
                      "patched_counts": (patched_report or {}).get("counts", {}),
                      "unresolved_operators": unresolved_ops,
                      "published": published, "state": str(state_path)}, ensure_ascii=False, indent=2))
    print("\n" + summary)
    if unresolved_ops:
        # 有公式、又缺算子 = 这周不算完成：清单已经写好，按它补算子后重跑
        raise StageFailed("算子缺口", "补丁也没盖住这些算子，必须补进算子库："
                          + "、".join(unresolved_ops)
                          + "（清单：reports/native/operator_gap_worklist.md）")


if __name__ == "__main__":
    try:
        main()
    except StageFailed as failure:
        print(json.dumps({"status": "failed", "stage": failure.stage, "detail": failure.detail},
                         ensure_ascii=False, indent=2))
        raise SystemExit(1)
