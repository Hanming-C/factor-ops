"""把「编译成对方标准格式」这件事渲染成一页对照视图（自包含 HTML）。

左：我们库里原来的写法（一行表达式）
中：编译器做了什么（字段落底、参数展开、目标契约）
右：对方读到的样子（spec.json + factor.py 的 compute）+ 验证结论

输入：字典 CSV + build/agentmatrix_bundles/_state.json（含验证结果）
输出：build/agentmatrix_bundles/view.html（单文件，无外部依赖，可离线发给别人）

对外只有 ``render_view()`` 一个入口；CLI 在 ``tools/render_agentmatrix_view.py``。
页面自动生成、不手工精修——数据只来自字典与 ``_state.json``，所以不会和产物脱节。
"""
from __future__ import annotations

import csv
import html
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from factor_ops.codegen import generate  # noqa: E402
from factor_ops.target_agentmatrix import (  # noqa: E402
    DEMO_COLUMNS,
    _windows,
    FIELD_SOURCES,
    SPEC_FIELDS,
    TARGET_CONTRACT,
    compile_record,
)

from .formula_record import STAGES, formula_record


def esc(text: str) -> str:
    return html.escape(text or "")


def display_path(path: Path) -> str:
    """对外显示的路径：只留文件名/相对片段，不暴露本机绝对路径（页面可能被分享或发布）。"""
    parts = Path(path).parts
    keep = [p for p in parts if p not in ("/",)] and parts[-2:] or parts[-1:]
    return "/".join(keep) or Path(path).name


def safe_windows(expression: str) -> list[int]:
    """滚动窗口参数（解析不了的表达式返回空，不因为一条坏表达式打断整页渲染）。"""
    try:
        return _windows(expression) if expression else []
    except SyntaxError:
        return []


def compute_body(factor_py: str, keep: int = 26) -> str:
    lines = factor_py.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith("def compute")), 0)
    body = lines[start:]
    if len(body) > keep:
        body = [*body[:keep], f"# …（共 {len(lines) - start} 行，完整见产物 factor.py）"]
    return "\n".join(body)


def spec_view(spec_text: str, keep: int = 22) -> str:
    lines = spec_text.splitlines()
    if len(lines) > keep:
        lines = [*lines[:keep], f"  …（共 {len(lines)} 行）"]
    return "\n".join(lines)


def field_map_html(fields: list[str], groups: list[str]) -> str:
    """把「标准字段 → 面板底层列」的落底关系画成小表。"""
    rows = []
    for name in [*fields, *groups]:
        source = FIELD_SOURCES.get(name)
        if source:
            columns, note = source
            rows.append(f"<tr><td><code>{esc(name)}</code></td><td>→</td>"
                        f"<td>{' + '.join(f'<code>{esc(c)}</code>' for c in columns)}</td>"
                        f"<td class='note'>{esc(note)}</td></tr>")
        elif name == "industry":
            rows.append(f"<tr><td><code>industry</code></td><td>→</td><td>行业分类（分组键）</td>"
                        f"<td class='note'>按当日行业截面分组；需行业分类数据</td></tr>")
        else:
            rows.append(f"<tr><td><code>{esc(name)}</code></td><td>→</td><td>需数据源提供</td>"
                        f"<td class='note'>计算时须提供该列</td></tr>")
    if not rows:
        rows.append("<tr><td colspan=4 class='note'>该因子没有字段依赖</td></tr>")
    return "<table class='map'>" + "".join(rows) + "</table>"


def verify_html(verify: dict | None) -> str:
    if not verify:
        return "<div class='note'>未验证（本轮未跑验证，或该因子被阻断）</div>"
    order = [("spec_schema", "spec 契约"), ("isolation", "自包含"), ("demo_panel", "demo 面板"),
             ("unit_tests", "单元测试"), ("manifest", "manifest 哈希"), ("parity", "与引擎逐点一致")]
    chips = []
    for key, label in order:
        item = verify.get(key) or {}
        status = item.get("status", "—")
        cls = {"passed": "ok", "skipped": "mute"}.get(status, "bad")
        extra = ""
        if key == "parity" and status == "passed":
            extra = f"（{item.get('common_valid', 0):,} 点，差 {item.get('max_abs_diff', 0)}）"
        if key == "demo_panel" and status == "insufficient_history":
            cls = "warn"
        chips.append(f"<span class='chip {cls}'>{esc(label)}: {esc(status)}{esc(extra)}</span>")
    return "<div class='chips'>" + "".join(chips) + "</div>"


def card(row: dict) -> str:
    item = row['item']
    label = item['status']
    cls = STAGES[label]
    expression = row["expression"] or "（字典未提供计算表达式）"
    body = [
        f"<details class='card' data-label='{esc(label)}'"
        f" data-name='{esc(row['factor_id'])} {esc(row['name_cn'])} {esc(expression)}'>",
        f"<summary><span class='dot {cls}'></span><b>{esc(row['name_cn'] or row['factor_id'])}</b>",
        f"<span class='mono tag'>{esc(row['factor_id'])}</span>",
        f"<span class='badge {cls}'>{esc(label)}</span>",
        f"<span class='mono expr-inline'>{esc(expression[:70])}</span></summary>",
        "<div class='cols'>",
    ]
    # ① 原样
    body.append("<section><h4>① 我们库里原来的样子</h4>")
    body.append(f"<pre class='mono'>{esc(expression)}</pre>")
    if row["category"]:
        tags = " / ".join(part for part in (row["category"], row["subcategory"]) if part)
        body.append(f"<p class='note'>字典类别：{esc(tags)}</p>")
    if row["definition"]:
        body.append(f"<p class='note'>{esc(row['definition'][:220])}</p>")
    if row["source"]:
        body.append(f"<p class='note'>来源：{esc(row['source'][:160])}</p>")
    body.append("</section>")
    # ② 编译器做的
    body.append("<section><h4>② 编译器做的事</h4>")
    if item.get('executable') and item['executable'] != expression:
        body.append(f"<p class='note'>转换后的表达式</p><pre>{esc(item['executable'])}</pre>")
    if item.get('missing_ops'):
        body.append(f"<p>需补实现：{esc(', '.join(item['missing_ops']))}</p>")
    if item['needed']:
        body.append(f"<p>{esc(item['needed'])}</p>")
    if row['fields'] or row['groups']:
        body.append(field_map_html(row['fields'], row['groups']))
    if row['windows']:
        body.append(f"<p class='note'>windows={row['windows']}</p>")
    if item['tree']:
        tree = json.dumps(item['tree'], ensure_ascii=False, indent=2)
        body.append(f"<details><summary>查看公式结构（JSON）</summary><pre class='small'>{esc(tree)}</pre></details>")
    body.append("</section>")
    # ③ 对方读到的
    body.append("<section><h4>③ 对方读到的样子</h4>")
    if row["compiled_files"]:
        body.append("<p class='note'>spec.json（节选）：</p>")
        body.append(f"<pre class='mono small'>{esc(spec_view(row['compiled_files']['spec.json']))}</pre>")
        body.append("<p class='note'>factor.py · compute(panel)（节选）：</p>")
        body.append(f"<pre class='mono small'>{esc(compute_body(row['compiled_files']['factor.py']))}</pre>")
        body.append(f"<p class='note'>产物目录：<code>build/agentmatrix_bundles/{esc(row['slug'])}/</code>"
                    f"（factor.py / spec.json / test_factor.py）</p>")
    else:
        body.append("<p class='note'>未生成产物。</p>")
    if row["compiled_files"] and row["verify"]:
        body.append(verify_html(row["verify"]))
    body.append("</section>")
    if row.get("native"):
        body.append(native_block(row["native"]))
    body.append("</div></details>")
    return "".join(body)


def native_block(native: dict) -> str:
    """④ 目标算子库这一栏：公式有没有进目标词汇、目标自己算出来什么。"""
    status = native.get("status", "")
    label = {
        "NATIVE_VERIFIED": "原生·已过目标验证器",
        "NATIVE_DATA": "原生公式·等真实列",
        "NATIVE_DEMO_WINDOW": "原生公式·窗口超 demo",
        "NATIVE_MISMATCH": "原生公式·两端口径有差异",
        "NATIVE_UNVERIFIED": "原生公式·未交叉核对",
        "NATIVE_FAILED": "原生公式·目标端跑不动",
        "BLOCKED_UPSTREAM_OP": "缺目标算子",
        "BLOCKED_FIELDS": "缺字段定义",
        "BLOCKED_WINDOW": "窗口未绑定",
        "BLOCKED_MODEL": "需模型实现（非算子问题）",
        "BLOCKED_SYNTAX": "原文不是公式",
        "BLOCKED_EMPTY": "没有公式",
    }.get(status, status)
    cls = {"NATIVE_VERIFIED": "ok", "NATIVE_DATA": "warn", "NATIVE_DEMO_WINDOW": "warn",
           "NATIVE_MISMATCH": "bad", "NATIVE_UNVERIFIED": "mute", "NATIVE_FAILED": "bad"}.get(status, "bad")
    body = [f"<section><h4>④ 目标自己的算子库（原生公式）</h4>",
            f"<div class='chips'><span class='chip {cls}'>{esc(label)}</span>"]
    verification = native.get("verification") or {}
    compute = verification.get("compute") or {}
    parity = verification.get("parity") or {}
    validator = verification.get("upstream_validator") or {}
    if compute:
        body.append(f"<span class='chip {'ok' if compute.get('status') == 'passed' else 'bad'}'>"
                    f"目标执行: {esc(compute.get('status', '—'))}</span>")
    if parity:
        body.append(f"<span class='chip {'ok' if parity.get('status') == 'passed' else ('warn' if parity.get('status') in ('mismatch_mask', 'blocked_window') else 'bad')}'>"
                    f"逐点比对: {esc(parity.get('status', '—'))}</span>")
    if validator:
        body.append(f"<span class='chip {'ok' if validator.get('status') == 'passed' else 'bad'}'>"
                    f"目标验证器: {esc(validator.get('status', '—'))}</span>")
    body.append("</div>")
    if native.get("native_formula"):
        body.append("<p class='note'>降级后的目标公式（目标编译器直接解析这一串）：</p>")
        body.append(f"<pre class='mono'>{esc(native['native_formula'])}</pre>")
    if native.get("required_fields"):
        body.append(f"<p class='note'>面板需提供：<code>{esc(', '.join(native['required_fields']))}</code></p>")
    if native.get("reason"):
        body.append(f"<p class='note'>{esc(native['reason'])}</p>")
    if parity.get("reason"):
        body.append(f"<p class='note'>比对说明：{esc(parity['reason'])}"
                    f"（有效点 {parity.get('common_points', 0):,}，缺失位置差 {parity.get('mask_mismatch', 0)}）</p>")
    evaluation = (validator or {}).get("evaluation") or {}
    if evaluation:
        body.append("<p class='note'>目标验证器给出的指标（仅证明链路通，不是有效性结论）："
                    f"IC {evaluation.get('rank_ic_mean')} · IR {evaluation.get('rank_ic_ir')} · "
                    f"覆盖 {evaluation.get('coverage_ratio')} · 截面 {evaluation.get('cross_section_count')}</p>")
    body.append("</section>")
    return "".join(body)


CSS = """
.native-box { margin:14px 0 18px; padding:12px 16px; background:#eef7f3; border:1px solid #cfe7dc;
  border-left:4px solid #1f9d55; border-radius:6px; }
.native-box p { margin:4px 0; }
.native-box code { background:#fff; border:1px solid #d8e6df; border-radius:3px; padding:0 4px; font-size:12px; }
:root { --bg:#f7f8fa; --card:#fff; --line:#e3e6ea; --ink:#1f2933; --mute:#7b8794; --ok:#1f9d55; --warn:#b7791f; --bad:#c53030; }
* { box-sizing: border-box; }
body { margin:0; padding:28px 34px 60px; background:var(--bg); color:var(--ink);
  font: 14px/1.6 -apple-system, "PingFang SC", "Helvetica Neue", sans-serif; }
h1 { font-size:21px; margin:0 0 4px; }
h1 small { font-size:12px; color:var(--mute); font-weight:400; margin-left:8px; }
.kpis { display:flex; gap:14px; flex-wrap:wrap; margin:18px 0 10px; }
.kpi { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:10px 16px; min-width:120px; }
.kpi b { display:block; font-size:22px; }
.kpi span { color:var(--mute); font-size:12px; }
.bar { display:flex; height:10px; border-radius:6px; overflow:hidden; margin:6px 0 22px; border:1px solid var(--line); }
.bar i { display:block; }
.toolbar { display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin:6px 0 16px; }
.toolbar button { border:1px solid var(--line); background:var(--card); border-radius:999px; padding:5px 12px; cursor:pointer; font-size:13px; }
.toolbar button.on { background:var(--ink); color:#fff; border-color:var(--ink); }
.toolbar input { border:1px solid var(--line); border-radius:8px; padding:6px 10px; min-width:260px; font-size:13px; }
.card { background:var(--card); border:1px solid var(--line); border-radius:10px; margin-bottom:8px; padding:2px 14px; }
.card[open] { padding-bottom:12px; }
summary { cursor:pointer; padding:9px 0; display:flex; gap:10px; align-items:center; flex-wrap:wrap; }
summary::-webkit-details-marker { display:none; }
.dot { width:9px; height:9px; border-radius:50%; display:inline-block; flex:0 0 auto; }
.dot.ok{background:var(--ok)} .dot.warn{background:var(--warn)} .dot.bad{background:var(--bad)} .dot.mute{background:#cbd2d9}
.badge { font-size:12px; border-radius:999px; padding:1px 9px; border:1px solid var(--line); }
.badge.ok{color:var(--ok);border-color:#bfe6cd;background:#f0faf3}
.badge.warn{color:var(--warn);border-color:#f0e0bd;background:#fdf9ef}
.badge.bad{color:var(--bad);border-color:#f3c6c6;background:#fdf2f2}
.badge.mute{color:var(--mute)}
.tag { color:var(--mute); font-size:12px; }
.expr-inline { color:var(--mute); font-size:12px; margin-left:auto; }
.cols { display:grid; grid-template-columns: minmax(0,1fr) minmax(0,1.1fr) minmax(0,1.3fr); gap:18px; }
@media (max-width: 1100px) { .cols { grid-template-columns: 1fr; } }
section h4 { font-size:12px; color:var(--mute); font-weight:600; margin:6px 0 8px; letter-spacing:.03em; }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
pre { background:#f2f4f7; border:1px solid var(--line); border-radius:8px; padding:9px 11px; overflow:auto; margin:0 0 8px; font-size:12.5px; }
pre.small { font-size:11.5px; max-height:340px; }
.note { color:var(--mute); font-size:12.5px; margin:4px 0; }
ul.tight { margin:4px 0 8px 16px; padding:0; } ul.tight li { font-size:12.5px; }
table.map { width:100%; border-collapse:collapse; font-size:12.5px; }
table.map td { border-bottom:1px solid var(--line); padding:4px 6px; vertical-align:top; }
.chips { display:flex; gap:6px; flex-wrap:wrap; margin-top:8px; }
.chip { font-size:11.5px; border-radius:6px; padding:2px 8px; border:1px solid var(--line); }
.chip.ok{color:var(--ok);background:#f0faf3} .chip.bad{color:var(--bad);background:#fdf2f2}
.chip.warn{color:var(--warn);background:#fdf9ef} .chip.mute{color:var(--mute)}
body {overflow-wrap:anywhere} #download{cursor:pointer;border:0;background:none;color:#215bb0;padding:0 0 14px} .bar .dot{height:100%} @media(max-width:600px){body{padding:14px}.cols{grid-template-columns:minmax(0,1fr)}.toolbar input{min-width:0;width:100%}}
footer { margin-top:26px; color:var(--mute); font-size:12px; }
a.back { display:inline-block; margin-left:10px; font-size:12px; color:#2563eb; text-decoration:none; }
"""

JS = """
document.getElementById('download').onclick = () => {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([document.getElementById('formulas').textContent], {type:'application/json'}));
  a.download = 'factor-formulas.json'; a.click(); setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
const cards = [...document.querySelectorAll('details.card')];
const filter = (label, text) => {
  cards.forEach(el => {
    const okStatus = !label || el.dataset.label === label;
    const okText = !text || (el.dataset.name || '').toLowerCase().includes(text);
    el.style.display = (okStatus && okText) ? '' : 'none';
  });
};
let current = '';
document.querySelectorAll('.toolbar button[data-label]').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.toolbar button[data-label]').forEach(b => b.classList.remove('on'));
    btn.classList.add('on');
    current = btn.dataset.label;
    filter(current, document.getElementById('q').value.toLowerCase());
  });
});
document.getElementById('q').addEventListener('input', e => filter(current, e.target.value.toLowerCase()));
document.querySelectorAll('.toolbar button[data-open]').forEach(btn => {
  btn.addEventListener('click', () => cards.forEach(el => { if (el.offsetParent !== null) el.open = btn.dataset.open === '1'; }));
});
"""


def load_native(native_report) -> dict:
    """读 native_sync 的产物报告，按 factor_id 建索引；没有就返回空。"""
    if not native_report:
        return {}
    path = Path(native_report)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return {entry.get("factor_id", ""): entry for entry in data.get("entries", [])}


def patch_line(summary_file) -> str:
    """补丁后的对照（若仓库里留了 reports/operator-patch/summary.json）。"""
    if not summary_file:
        return ""
    path = Path(summary_file)
    if not path.exists():
        return ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        after = data["after"]
        gained = data.get("gained_factors") or []
    except Exception:
        return ""
    return (f"<p class='note'>另外准备了目标算子补丁（15 个新算子，只增不改）：补上后进目标词汇 "
            f"<b>{after['compiled']} 条</b>、过目标验证器 <b>{after['verified']} 条</b>；"
            f"涉及 {esc('、'.join(gained))}。</p>")


def native_summary(entries: dict, gaps: list[str], patch_summary=None) -> str:
    """页面顶部一句话结论：多少条进了目标词汇、多少条过它自己的验证器。"""
    if not entries:
        return ""
    with_formula = sum(1 for item in entries.values() if item.get("expression"))
    compiled = sum(1 for item in entries.values() if str(item.get("status", "")).startswith("NATIVE_"))
    verified = sum(1 for item in entries.values() if item.get("status") == "NATIVE_VERIFIED")
    pct = lambda n: f"{n / with_formula * 100:.1f}%" if with_formula else "—"
    listing = "".join(f"<code>{esc(name)}</code> " for name in gaps)
    model_blocked = sum(1 for item in entries.values() if item.get("status") == "BLOCKED_MODEL")
    return (
        "<div class='native-box'>"
        f"<p><b>原生通道</b>：{with_formula} 条有公式 → <b>{compiled} 条（{pct(compiled)}）</b>已降级成目标公式词汇，"
        f"其中 <b>{verified} 条（{pct(verified)}）</b>通过目标验证器本体（含它自己的 IC / 覆盖率检查）。</p>"
        + (f"<p class='note'>目标还没有的算子（可补）：{listing}</p>" if listing else "")
        + (f"<p class='note'>另有 {model_blocked} 条卡在模型/映射实现上（不是算子问题）。</p>"
           if model_blocked else "")
        + "<p class='note'>原生通道的产物 <code>factor.py</code> 直接调用目标 <code>compile_formula</code>，"
          "计算走目标自己的算子库，没有第二套实现。</p>"
        + patch_line(patch_summary)
        + "</div>"
    )


def render_view(dictionary: Path, bundles: Path, out: Path | None = None,
                back_url: str | None = None, native_report=None,
                patch_summary=None) -> dict:
    """渲染对照页；返回 {out, records, compiled, ready, counts}。"""
    dictionary = Path(dictionary).expanduser()
    bundles = Path(bundles)
    with dictionary.open(encoding="utf-8-sig") as handle:
        records = list(csv.DictReader(handle))
    native_entries = load_native(native_report)
    native_gaps = sorted({name for item in native_entries.values()
                          if str(item.get("status", "")).startswith("BLOCKED_")
                          for name in (item.get("missing") or [])})
    state = json.loads((bundles / "_state.json").read_text(encoding="utf-8")) if (bundles / "_state.json").exists() else {}

    rows = []
    for record in records:
        result = compile_record(record)
        entry = (state.get("factors") or {}).get(result.factor_id) or {}
        if entry.get("verified_sha256") and entry.get("verified_sha256") != result.manifest()["files"]:
            entry = {}
        expression = result.expression
        try:
            generated = generate(expression) if expression else None
        except Exception:  # noqa: BLE001
            generated = None
        rows.append({
            "factor_id": result.factor_id,
            "name_cn": (record.get("name_cn") or "").strip(),
            "category": (record.get("category") or "").strip(),
            "item": formula_record(record, result),
            "subcategory": (record.get("subcategory") or "").strip(),
            "definition": (record.get("definition") or record.get("formula_expr") or "").strip(),
            "source": (record.get("link_original") or record.get("data_source") or "").strip(),
            "expression": record.get("calc_expr") or "",
            "status": result.status,
            "reason": result.reason,
            "slug": result.slug,
            "fields": generated.fields if generated else [],
            "groups": generated.groups if generated else [],
            "required_fields": result.required_fields,
            "windows": safe_windows(expression),
            "ddof_zero": "stddev" in expression or "ts_std" in expression,
            "compiled_files": result.files if result.compiled else None,
            "verify": entry.get("verify") or None,
            "native": native_entries.get(result.factor_id) or None,
        })

    counts: dict[str, int] = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    with_expr = sum(1 for row in rows if row["expression"])
    compiled = counts.get("COMPILED", 0) + counts.get("COMPILED_DEMO_BLOCKED", 0)
    ready = sum(1 for row in rows if (row["verify"] or {}).get("parity", {}).get("status") == "passed")
    items = [row['item'] for row in rows]
    totals = {stage: sum(i['status'] == stage for i in items) for stage in STAGES}
    structured = sum(i['tree'] is not None for i in items)
    payload = json.dumps(items, ensure_ascii=False).replace('<', r'\u003c')
    bar = ''.join(f"<i class='dot {STAGES[k]}' style='border-radius:0;width:{n/max(1,len(rows))*100}%' title='{k}: {n}'></i>" for k,n in totals.items())
    buttons = ''.join(f"<button data-label='{k}'>{k} ({n})</button>" for k,n in totals.items())

    body = [
        '<!doctype html><meta charset=utf-8><meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>因子 → AgentMatrix 标准格式：对照视图</title>",
        f"<style>{CSS}</style>",
        "<h1>因子 → AgentMatrix 标准格式：对照视图",
        (f"<a class='back' href=\"{esc(back_url)}\">← 回到因子字典</a>" if back_url else ""),
        f"<small>生成于 {datetime.now().strftime('%Y-%m-%d %H:%M')}　｜　字典：{esc(display_path(dictionary))}"
        f"　｜　状态：{esc(display_path(bundles / '_state.json'))}</small></h1>",
        f"<p>共 {len(rows)} 条 · {with_expr} 条有计算表达式，其中 {structured} 条已转成机器可读的公式结构。</p>",
        "<p class='note'>没有公式指未填写计算表达式。等待数据包括还需补参数、模型输出或计算实现的记录。可编译指已生成提交三文件，仍须提供列出的输入；不代表已接入真实数据或因子有效。</p>",
        f"<div class='bar'>{bar}</div>",
        native_summary(native_entries, native_gaps, patch_summary),
        "<div class='toolbar'><button data-label='' class='on'>全部</button>", buttons,
        "<button data-open='1'>展开可见项</button><button data-open='0'>收起</button>",
        "<input id='q' placeholder='搜索因子 ID / 名称 / 表达式…'></div>",
        '<button id="download">下载全部公式记录（JSON）</button>',
        f'<script type="application/json" id="formulas">{payload}</script>',
        *[card(row) for row in rows],
        f"<footer>由 factor-ops 的 <code>tools/render_agentmatrix_view.py</code> 自动生成；"
        f"数据来自字典与编译状态文件，不要手工编辑本页。目标契约：{esc(TARGET_CONTRACT)}；"
        f"spec.json 合法字段 {len(SPEC_FIELDS)} 个。</footer>",
        f"<script>{JS}</script>",
    ]
    target = Path(out) if out else bundles / "view.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(body), encoding="utf-8")
    return {"out": str(target.resolve()), "records": len(rows), "compiled": compiled,
            "ready": ready, "counts": totals, "structured": structured}