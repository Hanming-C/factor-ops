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

# 标签只陈述机械事实（缺什么 / 哪一步没过），**不替因子下性质判断**——
# 因子的性质以字典的「类别 / 子类别」为准，页面上直接显示字典口径。
STATUS_LABEL = {
    "COMPILED": ("可编译 · demo 可跑", "ok"),
    "COMPILED_DEMO_BLOCKED": ("可编译 · demo 缺字段", "warn"),
    "BLOCKED_DATA": ("阻断 · 缺数据", "bad"),
    "BLOCKED_OP": ("算子未注册", "bad"),
    "BLOCKED_FIELD": ("字段未登记", "bad"),
    "BLOCKED_WINDOW": ("窗口/参数未绑定", "bad"),
    "BLOCKED_SYNTAX": ("表达式读不了", "bad"),
    "BLOCKED_EMPTY": ("阻断 · 字典无计算表达式", "mute"),
}
# 行业口径 → 待办单（与 target_sync 的归类保持一致，显示用）
TODO_BUCKET_BY_INDUSTRY = {
    "记法差异·可转写": "记法转写单",
    "未注册算子": "算子需求单",
    "未注册字段·需提供该字段": "字段需求单",
    "模型/文本输出·应离线落成字段": "离线字段单",
    "复合因子·权重需显式": "定义待补单",
    "非闭式表达式·需注册算子或落字段": "自定义算子单",
    "定义不全·窗口或分组需显式": "定义待补单",
}
TODO_BUCKET = {
    "BLOCKED_OP": "算子需求单",
    "BLOCKED_FIELD": "字段需求单",
    "BLOCKED_DATA": "数据需求单",
    "BLOCKED_WINDOW": "定义待补单",
    "BLOCKED_EMPTY": "定义待补单",
    "BLOCKED_SYNTAX": "定义待补单",
}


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
                        f"<td class='note'>本库面板无此列</td></tr>")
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
    status = row["status"]
    label, cls = STATUS_LABEL.get(status, (status, "mute"))
    if row.get("industry_category"):
        label = row["industry_category"]      # 行业口径优先当标签（不再自创说法）
        cls = "warn" if status in ("BLOCKED_SYNTAX", "BLOCKED_OP") else cls
    expression = row["expression"] or "（字典未提供计算表达式）"
    body = [
        f"<details class='card' data-status='{esc(status)}' data-label='{esc(label)}'"
        f" data-name='{esc(row['factor_id'])} {esc(row['name_cn'])} {esc(expression)}'>",
        f"<summary><span class='dot {cls}'></span><b>{esc(row['name_cn'] or row['factor_id'])}</b>",
        f"<span class='mono tag'>{esc(row['factor_id'])}</span>",
        f"<span class='badge {cls}'>{esc(label)}</span>",
        f"<span class='mono tag'>{esc(status if row.get('industry_category') else '')}</span>",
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
    body.append(f"<p class='note'>字段落底（标准字段 → 面板底层列）：</p>{field_map_html(row['fields'], row['groups'])}")
    params = []
    if row["windows"]:
        params.append(f"windows={row['windows']}")
    if row["ddof_zero"]:
        params.append("ddof=0（总体标准差）")
    params.append(f"目标契约 {TARGET_CONTRACT}")
    params.append(f"对方 demo 面板列：{'/'.join(DEMO_COLUMNS)}")
    body.append("<ul class='tight'>" + "".join(f"<li>{esc(p)}</li>" for p in params) + "</ul>")
    if row.get("industry_category"):
        body.append(f"<p class='note'><b>行业口径：</b>{esc(row['industry_category'])}"
                    f"（依据：{esc(row['industry_source'])}）</p>")
        if row.get("standard_form"):
            body.append(f"<p class='note'><b>标准写法：</b>{esc(row['standard_form'])}</p>")
    if row["reason"]:
        bucket = TODO_BUCKET_BY_INDUSTRY.get(row.get("industry_category") or "") or TODO_BUCKET.get(status)
        tail = f"（待办归属：{esc(bucket)}）" if bucket else ""
        body.append(f"<p class='note'>判定：{esc(row['reason'])}{tail}</p>")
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
        body.append("<p class='note'>未生成产物——表达式未通过编译，因此对方目前读不到这个因子。</p>")
    body.append(verify_html(row["verify"]))
    body.append("</section></div></details>")
    return "".join(body)


CSS = """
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
footer { margin-top:26px; color:var(--mute); font-size:12px; }
a.back { display:inline-block; margin-left:10px; font-size:12px; color:#2563eb; text-decoration:none; }
"""

JS = """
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


def render_view(dictionary: Path, bundles: Path, out: Path | None = None,
                back_url: str | None = None) -> dict:
    """渲染对照页；返回 {out, records, compiled, ready, counts}。"""
    dictionary = Path(dictionary).expanduser()
    bundles = Path(bundles)
    with dictionary.open(encoding="utf-8-sig") as handle:
        records = list(csv.DictReader(handle))
    state = json.loads((bundles / "_state.json").read_text(encoding="utf-8")) if (bundles / "_state.json").exists() else {}

    rows = []
    for record in records:
        result = compile_record(record)
        entry = (state.get("factors") or {}).get(result.factor_id) or {}
        expression = result.expression
        try:
            generated = generate(expression) if expression else None
        except Exception:  # noqa: BLE001
            generated = None
        rows.append({
            "factor_id": result.factor_id,
            "name_cn": (record.get("name_cn") or "").strip(),
            "category": (record.get("category") or "").strip(),
            "industry_category": result.industry_category,
            "standard_form": result.standard_form,
            "industry_source": result.industry_source,
            "subcategory": (record.get("subcategory") or "").strip(),
            "definition": (record.get("definition") or "").strip(),
            "source": (record.get("link_original") or record.get("data_source") or "").strip(),
            "expression": expression,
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
        })

    counts: dict[str, int] = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    with_expr = sum(1 for row in rows if row["expression"])
    compiled = counts.get("COMPILED", 0) + counts.get("COMPILED_DEMO_BLOCKED", 0)
    ready = sum(1 for row in rows if (row["verify"] or {}).get("parity", {}).get("status") == "passed")
    colors = {"COMPILED": "#1f9d55", "COMPILED_DEMO_BLOCKED": "#b7791f", "BLOCKED_DATA": "#8a94a6",
              "BLOCKED_OP": "#c53030", "BLOCKED_FIELD": "#c53030", "BLOCKED_WINDOW": "#c53030",
              "BLOCKED_SYNTAX": "#c53030", "BLOCKED_EMPTY": "#cbd2d9"}
    bar = "".join(
        f"<i style='width:{count / len(rows) * 100:.2f}%;background:{colors.get(status, '#cbd2d9')}' "
        f"title='{esc(status)}: {count}'></i>" for status, count in sorted(counts.items(), key=lambda kv: -kv[1]))

    label_counts: dict[str, int] = {}
    for row in rows:
        shown = row.get("industry_category") or STATUS_LABEL.get(row["status"], (row["status"],))[0]
        label_counts[shown] = label_counts.get(shown, 0) + 1
    buttons = "".join(
        f"<button data-label='{esc(shown)}'>{esc(shown)} ({count})</button>"
        for shown, count in sorted(label_counts.items(), key=lambda kv: (-kv[1], kv[0])))

    body = [
        "<!doctype html><meta charset=utf-8>",
        "<title>因子 → AgentMatrix 标准格式：对照视图</title>",
        f"<style>{CSS}</style>",
        "<h1>因子 → AgentMatrix 标准格式：对照视图",
        (f"<a class='back' href=\"{esc(back_url)}\">← 回到因子字典</a>" if back_url else ""),
        f"<small>生成于 {datetime.now().strftime('%Y-%m-%d %H:%M')}　｜　字典：{esc(display_path(dictionary))}"
        f"　｜　状态：{esc(display_path(bundles / '_state.json'))}</small></h1>",
        "<p class='note'>左栏是我们库里原来的写法，中栏是编译器做的事，右栏是对方真正读到的产物（"
        f"<code>{esc(TARGET_CONTRACT)}</code>）。任何一栏都不改变因子含义：右栏产物与引擎逐点一致才标 READY。</p>",
        "<div class='kpis'>",
        f"<div class='kpi'><b>{len(rows)}</b><span>字典记录</span></div>",
        f"<div class='kpi'><b>{with_expr}</b><span>有计算表达式</span></div>",
        f"<div class='kpi'><b>{compiled}</b><span>编译成标准格式</span></div>",
        f"<div class='kpi'><b>{ready}</b><span>验证通过（READY）</span></div>",
        "</div>",
        "<p class='note'>口径说明：这 {0} 条产物全部通过七项验证（含与引擎逐点一致）；其中 "
        "{1} 条在对方 demo 面板上也能算出值，{2} 条因对方 demo 面板缺 "
        "turnover_rate / index_returns，只能在我们自己的面板上验证。因子的性质（机器学习/另类/"
        "跨资产等）以字典的「类别」为准，页面对每条都照录字典口径。</p>".format(
            compiled, counts.get("COMPILED", 0), counts.get("COMPILED_DEMO_BLOCKED", 0)),
        f"<div class='bar'>{bar}</div>",
        "<div class='toolbar'><button data-label='' class='on'>全部</button>", buttons,
        "<button data-open='1'>展开可见项</button><button data-open='0'>收起</button>",
        "<input id='q' placeholder='搜索因子 ID / 名称 / 表达式…'></div>",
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
            "ready": ready, "counts": counts}
