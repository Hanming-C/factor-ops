"""增量同步：字典里有新因子进来时，自动编译 → 验证 → 记状态 → 出待办 → 出报告。

设计目标是「以后不用人盯」：

* **增量**：按记录指纹（factor_id + 表达式 + 关键元数据）比对状态文件，只重编新增/变更的；
* **幂等**：同一份字典跑第二次不重写产物、不改状态结论（哈希一致）；
* **可续**：这次因缺算子/缺字段/缺数据被阻断的，等条件补齐后重跑会自动转成产物，不需要改代码；
* **不丢**：字典里删掉的因子标 `RETIRED`，产物与历史保留，不做静默删除；
* **可审计**：每个因子留下首次发现时间、最近编译、最近验证、指纹与产物哈希、状态变更历史；
* **待办自动化**：阻断项自动归类成算子需求单 / 字段需求单 / 数据需求单 / 定义待补单。

写入范围只有自己的 `out_dir`；目标仓库始终只读。
"""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .target_agentmatrix import (
    BLOCKED_DATA,
    BLOCKED_EMPTY,
    BLOCKED_FIELD,
    BLOCKED_OP,
    BLOCKED_SYNTAX,
    BLOCKED_WINDOW,
    STATUS_COMPILED,
    STATUS_DEMO_BLOCKED,
    compile_record,
    slug_for,
)
from .target_verify import summarize, verify_bundle

STATE_SCHEMA = 1
BUNDLE_FILES = ("factor.py", "spec.json", "test_factor.py")
HISTORY_LIMIT = 5

ACTION_NEW = "NEW"
ACTION_CHANGED = "CHANGED"
ACTION_UNCHANGED = "UNCHANGED"
ACTION_REBUILD = "REBUILD"
ACTION_RETIRED = "RETIRED"

# 阻断状态 → 待办单据（谁去解决什么）
TODO_BUCKETS = {
    BLOCKED_OP: ("operators", "缺算子：需要登记新算子或证明可用已有算子等价表达"),
    BLOCKED_FIELD: ("fields", "缺字段登记：需要把字段写进契约并给出口径"),
    BLOCKED_DATA: ("data", "缺数据：字段已登记但当前数据源没有"),
    BLOCKED_WINDOW: ("definitions", "定义不全：窗口/参数未绑定，需回原文确认"),
    BLOCKED_EMPTY: ("definitions", "字典没有计算表达式"),
    BLOCKED_SYNTAX: ("definitions", "表达式读不了：按行业口径分类后处理"),
}

# 行业口径 → 待办单据（优先于内部状态码；模型/文本类不该占算子需求单）
TODO_BUCKETS_BY_INDUSTRY = {
    "记法差异·可转写": ("notation", "可转写：改成标准记法即可（不需要新算子）"),
    "未注册算子": ("operators", "注册自定义算子后可用（Qlib：qlib.init(custom_ops=[...])）"),
    "未注册字段·需提供该字段": ("fields", "字段未登记：写进契约并给出口径"),
    "模型/文本输出·应离线落成字段": ("offline_fields", "模型/文本先离线算成字段，表达式只做统计变换——不占算子需求单"),
    "复合因子·权重需显式": ("definitions", "复合因子：展开成显式加权和并写清权重"),
    "非闭式表达式·需注册算子或落字段": ("custom_ops", "非闭式（回归/优化）设定：注册自定义算子，或离线落成字段"),
    "定义不全·窗口或分组需显式": ("definitions", "定义不全：窗口/分组/权重需显式，不许猜"),
}


def now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def fingerprint(record: dict) -> str:
    """记录指纹：表达式或关键元数据变了就要重编。"""
    relevant = {key: str(record.get(key) or "").strip() for key in
                ("factor_id", "calc_expr", "name_cn", "definition", "formula_expr",
                 "coverage", "category", "subcategory")}
    relevant["operator_defs"] = record.get("operator_defs") or {}
    relevant["compiler"] = __version__
    payload = json.dumps(relevant, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def load_state(path: Path) -> dict:
    if not Path(path).exists():
        return {"schema_version": STATE_SCHEMA, "target": "agentmatrix-research",
                "generator": f"factor-ops {__version__}", "updated_at": "", "factors": {},
                "slug_index": {}, "runs": []}
    state = json.loads(Path(path).read_text(encoding="utf-8"))
    state.setdefault("factors", {})
    state.setdefault("slug_index", {})
    state.setdefault("runs", [])
    return state


def save_state(path: Path, state: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(state, ensure_ascii=False, indent=2) + "\n"
    path.write_text(payload, encoding="utf-8")


def resolve_slugs(records: list[dict], state: dict) -> tuple[dict, dict]:
    """factor_id → 目录名。已分配的沿用；新出现的冲突加指纹后缀，保证稳定且不重名。"""
    taken: dict[str, str] = dict(state.get("slug_index") or {})
    mapping: dict[str, str] = {}
    for record in sorted(records, key=lambda item: str(item.get("factor_id") or "")):
        factor_id = str(record.get("factor_id") or "").strip()
        if not factor_id:
            continue
        current = next((slug for slug, owner in taken.items() if owner == factor_id), None)
        if current:
            mapping[factor_id] = current
            continue
        slug = slug_for(factor_id)
        if slug in taken:
            slug = f"{slug}_{hashlib.sha1(factor_id.encode('utf-8')).hexdigest()[:6]}"
        taken[slug] = factor_id
        mapping[factor_id] = slug
    return mapping, taken


def plan(record: dict, state: dict, bundle_dir: Path) -> str:
    """按指纹与产物存在性判动作。阻断项本来就没有产物，不算 REBUILD。

    阻断项每轮都会重跑一次编译判定（只解析，不算数），所以「算子补上 / 数据到位」
    这类库侧变化不需要字典改动就能自动转成产物——这正是自动化要的那一环。
    """
    factor_id = str(record.get("factor_id") or "").strip()
    entry = (state.get("factors") or {}).get(factor_id)
    if entry is None:
        return ACTION_NEW
    if entry.get("fingerprint") != fingerprint(record):
        return ACTION_CHANGED
    if entry.get("status") in (STATUS_COMPILED, STATUS_DEMO_BLOCKED) and not bundle_dir.exists():
        return ACTION_REBUILD
    return ACTION_UNCHANGED


def _bundle_hashes(directory: Path) -> dict:
    hashes = {}
    for name in BUNDLE_FILES:
        path = directory / name
        hashes[name] = hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest() \
            if path.exists() else ""
    return hashes


@dataclass
class SyncResult:
    records: int = 0
    counts: dict = field(default_factory=dict)
    actions: dict = field(default_factory=dict)
    compiled: list = field(default_factory=list)
    rows: list = field(default_factory=list)
    verification: dict = field(default_factory=dict)
    todos: dict = field(default_factory=dict)
    duplicates: list = field(default_factory=list)
    retired: list = field(default_factory=list)
    out_dir: str = ""
    state_path: str = ""
    report_path: str = ""
    export_dir: str = ""

    def as_json(self) -> dict:
        return {
            "records": self.records,
            "actions": self.actions,
            "compile_counts": self.counts,
            "bundles_written": len(self.compiled),
            "verification": self.verification,
            "todos": {bucket: len(items) for bucket, items in self.todos.items()},
            "duplicates": len(self.duplicates),
            "retired": len(self.retired),
            "out_dir": self.out_dir,
            "state_path": self.state_path,
            "report_path": self.report_path,
            "export_dir": self.export_dir,
        }


def _write_todos(out_dir: Path, rows: list[dict], duplicates: list[dict]) -> dict:
    """把阻断项自动归类成需求单，每条附示例表达式与受影响因子。"""
    buckets: dict[str, list[dict]] = {"notation": [], "operators": [], "custom_ops": [],
                                      "offline_fields": [], "fields": [], "data": [], "definitions": []}
    for row in rows:
        industry = (row.get("industry_category") or "").strip()
        bucket = (TODO_BUCKETS_BY_INDUSTRY.get(industry)
                  or TODO_BUCKETS.get(row["status"], (None, None)))[0]
        if not bucket:
            continue
        buckets[bucket].append({
            "factor_id": row["factor_id"],
            "expression": row["expression"],
            "reason": row["reason"],
            "functions": row.get("functions", ""),
            "fields": row.get("library_fields", ""),
            "industry": industry,
        })
    todo_dir = out_dir / "todo"
    todo_dir.mkdir(parents=True, exist_ok=True)
    titles = {
        "notation": "记法转写单（改成标准记法即可）",
        "operators": "算子需求单（注册自定义算子后可用）",
        "custom_ops": "自定义算子单（非闭式：回归/优化设定）",
        "offline_fields": "离线字段单（模型/文本输出——先落成字段，不占算子需求单）",
        "fields": "字段需求单（未登记字段）",
        "data": "数据需求单（字段已登记、数据源没有）",
        "definitions": "定义待补单（窗口/参数/表达式不全）",
    }
    for bucket, items in buckets.items():
        lines = [f"# {titles[bucket]}", "",
                 f"共 {len(items)} 条。补齐后重跑 `python3 tools/agentmatrix_sync.py` 会自动转入产物。", ""]
        if items:
            lines += ["| 因子 | 表达式 | 行业口径 | 原因 |", "|---|---|---|---|"]
            lines += [f"| {item['factor_id']} | `{item['expression'][:90]}` | {item['industry'] or '—'} | {item['reason']} |"
                      for item in sorted(items, key=lambda entry: entry["factor_id"])]
        (todo_dir / f"{bucket}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    lines = ["# 重复候选（同一表达式多个因子 ID）", "",
             f"共 {len(duplicates)} 组。同一表达式重复入库时只保留一个目录名，另一个不重复提交。", ""]
    if duplicates:
        lines += ["| 表达式 | 因子 |", "|---|---|"]
        lines += [f"| `{item['expression'][:90]}` | {', '.join(item['factor_ids'])} |"
                  for item in duplicates]
    (todo_dir / "duplicates.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {bucket: items for bucket, items in buckets.items()}


def _find_duplicates(rows: list[dict]) -> list[dict]:
    grouped: dict[str, list[str]] = {}
    for row in rows:
        expression = (row.get("expression") or "").strip()
        if expression:
            grouped.setdefault(expression, []).append(row["factor_id"])
    return [{"expression": expression, "factor_ids": sorted(ids)}
            for expression, ids in sorted(grouped.items()) if len(ids) > 1]


def render_report(result: SyncResult, *, title: str = "AgentMatrix 提交目录增量同步") -> str:
    lines = [
        f"# {title}",
        "",
        f"**时间**：{now()}　｜　**生成器**：factor-ops {__version__}　｜　**目标契约**："
        "`submissions/{factor.py,spec.json,test_factor.py}`",
        "",
        "## 本次动作",
        "",
        f"- 字典记录：{result.records} 条",
        f"- 新增：{result.actions.get(ACTION_NEW, 0)}　变更：{result.actions.get(ACTION_CHANGED, 0)}"
        f"　未变：{result.actions.get(ACTION_UNCHANGED, 0)}"
        f"　重建：{result.actions.get(ACTION_REBUILD, 0)}　失效：{result.actions.get(ACTION_RETIRED, 0)}",
        f"- 写出产物：{len(result.compiled)} 个目录（`{result.out_dir}`）",
        "",
        "## 编译状态分布",
        "",
        "| 状态 | 条数 |",
        "|---|---|",
    ]
    for status, count in sorted(result.counts.items()):
        lines.append(f"| {status} | {count} |")
    lines += ["", "## 验证（七项，全过才算 READY）", ""]
    verification = result.verification or {}
    if verification:
        lines += ["| 检查 | 结果 |", "|---|---|"]
        for key, value in verification.items():
            if not isinstance(value, dict):
                continue
            rendered = "　".join(f"{status}: {count}" for status, count in value.items())
            lines.append(f"| {key} | {rendered} |")
        lines.append(f"| READY（可提交） | {verification.get('ready', 0)} / {verification.get('total', 0)} |")
    else:
        lines.append("本次未跑验证（`--no-verify` 或未给面板）。")
    lines += ["", "## 待办（自动归类）", "", "| 单据 | 条数 | 文件 |", "|---|---|---|"]
    for bucket, items in sorted(result.todos.items()):
        lines.append(f"| {bucket} | {len(items)} | `todo/{bucket}.md` |")
    lines.append(f"| duplicates | {len(result.duplicates)} | `todo/duplicates.md` |")
    lines.append("\n未展开的算子见 `operator_gaps.json`；全部未编译公式见 `compile_gaps.json`，不以待办分组代替覆盖率。")
    if result.retired:
        lines += ["", "## 字典里已消失（标 RETIRED，产物保留）", ""]
        lines += [f"- {factor_id}" for factor_id in result.retired]
    lines += ["", "## 产物状态明细（前 30 行）", "",
              "| 目录 | 因子 | 状态 | demo 可用 | 需字段 |", "|---|---|---|---|---|"]
    for row in result.rows[:30]:
        lines.append(f"| {row['factor_name']} | {row['factor_id']} | {row['status']} | "
                     f"{'是' if row.get('demo_ready') else '否'} | {' '.join(row.get('required_fields', []))} |")
    if len(result.rows) > 30:
        lines.append(f"| … | 其余 {len(result.rows) - 30} 条见 `submission_index.csv` | | | |")
    lines += ["", f"状态文件：`{result.state_path}`；明细索引：`submission_index.csv`。", ""]
    return "\n".join(lines) + "\n"


def sync(records: list[dict], *, out_dir: Path, state_path: Path | None = None,
         teacher_repo: Path | None = None, ctx=None, full: bool = False,
         verify: bool = True, export_dir: Path | None = None,
         report_dir: Path | None = None) -> SyncResult:
    """跑一次增量同步。``records`` 是字典里的原始行（dict 列表）。"""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    state_path = Path(state_path) if state_path else out_dir / "_state.json"
    state = load_state(state_path)
    slugs, taken = resolve_slugs(records, state)

    result = SyncResult(records=len(records), out_dir=str(out_dir.resolve()),
                        state_path=str(state_path.resolve()))
    actions: dict[str, int] = {ACTION_NEW: 0, ACTION_CHANGED: 0, ACTION_UNCHANGED: 0,
                               ACTION_REBUILD: 0, ACTION_RETIRED: 0}
    seen: set[str] = set()

    for record in records:
        factor_id = str(record.get("factor_id") or "").strip()
        if not factor_id or factor_id in seen:
            continue
        seen.add(factor_id)
        slug = slugs[factor_id]
        bundle_dir = out_dir / slug
        action = ACTION_CHANGED if full else plan(record, state, bundle_dir)
        result_compile = compile_record(record)
        if result_compile.compiled and result_compile.slug != slug:
            result_compile.slug = slug
            spec = json.loads(result_compile.files['spec.json'])
            spec['factor_name'] = slug
            result_compile.files['spec.json'] = json.dumps(spec,ensure_ascii=False,indent=2)+'\n'
        entry = (state["factors"].get(factor_id) or {})
        previous_status = entry.get("status")
        bundle_missing = not (bundle_dir / "spec.json").exists()
        # 「上次被阻断、这次能编」也算变更：这类升级不需要改字典，必须自动落产物
        if (action == ACTION_UNCHANGED and result_compile.compiled and bundle_missing
                and previous_status not in (None, ACTION_NEW)):
            action = ACTION_CHANGED
        actions[action] = actions.get(action, 0) + 1
        entry.update({
            "slug": slug,
            "fingerprint": fingerprint(record),
            "status": result_compile.status,
            "demo_ready": result_compile.demo_ready,
            "required_fields": result_compile.required_fields,
            "reason": result_compile.reason,
            "expression": result_compile.expression,
        })
        entry.setdefault("first_seen", now())
        if result_compile.compiled:
            write = (action in (ACTION_NEW, ACTION_CHANGED, ACTION_REBUILD) or full
                     or bundle_missing)
            if write or any(not (bundle_dir/k).is_file() or (bundle_dir/k).read_text(encoding="utf-8") != val for k,val in result_compile.files.items()):
                entry.update(ready=False, verify={}, verified_sha256=None)
                bundle_dir.mkdir(parents=True, exist_ok=True)
                for name, text in result_compile.files.items():
                    (bundle_dir / name).write_text(text, encoding="utf-8")
                (bundle_dir / "manifest.json").write_text(
                    json.dumps(result_compile.manifest(), ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
                result.compiled.append(slug)
                entry["history"] = [*entry.get("history", []),
                                    {"at": now(), "event": action.lower(), "status": result_compile.status}][-HISTORY_LIMIT:]
            entry["last_compiled"] = now()
            entry["bundle_sha256"] = _bundle_hashes(bundle_dir)
        else:
            entry.update(ready=False, verify={}, verified_sha256=None)
        state["factors"][factor_id] = entry
        result.rows.append({
            "factor_id": factor_id, "factor_name": slug, "status": result_compile.status,
            "demo_ready": result_compile.demo_ready, "required_fields": result_compile.required_fields,
            "functions": result_compile.functions, "library_fields": result_compile.fields,
            "expression": result_compile.expression, "reason": result_compile.reason,
            "missing_ops": result_compile.missing_ops,
            "industry_category": result_compile.industry_category,
            "standard_form": result_compile.standard_form,
        })

    # 字典里已消失的因子：标 RETIRED，保留产物，不静默删除
    for factor_id, entry in state["factors"].items():
        if factor_id not in seen and entry.get("status") != ACTION_RETIRED:
            entry["status"] = ACTION_RETIRED
            entry["reason"] = "字典中已不存在（产物保留，不再提交）"
            entry["history"] = [*entry.get("history", []),
                                {"at": now(), "event": "retired", "status": ACTION_RETIRED}][-HISTORY_LIMIT:]
            result.retired.append(factor_id)

    # 验证：本次写出的产物，以及状态里缺验证的已编译产物
    if verify:
        to_verify = [out_dir / slug for slug in result.compiled]
        for factor_id, entry in state["factors"].items():
            if entry.get("status") not in (STATUS_COMPILED, STATUS_DEMO_BLOCKED):
                continue
            directory = out_dir / str(entry.get("slug"))
            if directory in to_verify or not directory.exists():
                continue
            stored = entry.get("verify") or {}
            if stored and entry.get("verified_sha256") == entry.get("bundle_sha256") and not full:
                continue
            to_verify.append(directory)
        verification_rows = []
        for directory in to_verify:
            row = verify_bundle(directory, teacher_repo=teacher_repo, ctx=ctx)
            verification_rows.append(row)
            entry = state["factors"].get(str(row.get("factor_id") or ""))
            if isinstance(entry, dict):
                entry["verify"] = {key: value for key, value in row.items()
                                   if key in ("spec_schema", "isolation", "demo_panel", "unit_tests",
                                              "target_ci", "parity", "manifest")}
                entry["ready"] = bool(row.get("ready"))
                entry["last_verified"] = now()
                entry["verified_sha256"] = entry.get("bundle_sha256")
        result.verification = summarize(verification_rows)
        result.verification["checked"] = len(verification_rows)

    result.actions = actions
    result.counts = {status: sum(1 for row in result.rows if row["status"] == status)
                     for status in sorted({row["status"] for row in result.rows})}
    gaps = {}
    for row in result.rows:
        for name in row['missing_ops']:
            gaps.setdefault(name, []).append(row['factor_id'])
    pending = [r for r in result.rows if r['expression'] and r['status'] not in (STATUS_COMPILED,STATUS_DEMO_BLOCKED)]
    (out_dir/'compile_gaps.json').write_text(json.dumps(pending,ensure_ascii=False,indent=2),encoding='utf-8')
    (out_dir/'operator_gaps.json').write_text(json.dumps(gaps,ensure_ascii=False,indent=2),encoding='utf-8')
    result.todos = _write_todos(out_dir, result.rows, _find_duplicates(result.rows))
    result.duplicates = _find_duplicates(result.rows)

    with (out_dir / "submission_index.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["factor_id", "factor_name", "status", "demo_ready",
                                                    "ready", "required_fields", "expression", "reason"])
        writer.writeheader()
        for row in result.rows:
            entry = state["factors"].get(row["factor_id"], {})
            writer.writerow({**{key: row[key] for key in ("factor_id", "factor_name", "status",
                                                          "demo_ready", "required_fields",
                                                          "expression", "reason")},
                             "ready": entry.get("ready", "")})

    if export_dir:
        target = Path(export_dir)
        exported = 0
        for row in result.rows:
            entry = state["factors"].get(row["factor_id"], {})
            if not entry.get("ready"):
                continue
            destination = target / row["factor_name"]
            destination.mkdir(parents=True, exist_ok=True)
            for name in BUNDLE_FILES:
                source = out_dir / row["factor_name"] / name
                if source.exists():
                    shutil.copyfile(source, destination / name)
            exported += 1
        result.export_dir = f"{target.resolve()}（{exported} 个 READY 产物）"

    state["slug_index"] = taken
    state["generator"] = f"factor-ops {__version__}"
    state["updated_at"] = now()
    state["runs"] = [*state.get("runs", []), {
        "at": now(), "records": len(records), "actions": actions,
        "bundles_written": len(result.compiled), "ready": result.verification.get("ready"),
    }][-20:]
    save_state(state_path, state)

    destination = Path(report_dir) if report_dir else out_dir / "reports"
    destination.mkdir(parents=True, exist_ok=True)
    report_path = destination / f"sync_{datetime.now().strftime('%Y-%m-%d')}.md"
    report_path.write_text(render_report(result), encoding="utf-8")
    result.report_path = str(report_path.resolve())
    return result