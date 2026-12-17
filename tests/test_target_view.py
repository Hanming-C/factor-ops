"""对照视图（factor_ops.target_view）的行为测试。

锁三件事：页面能生成、三栏内容都在（原式 / 字段落底 / 产物 + 验证）、坏表达式不打断整页。
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

from factor_ops.target_view import render_view, safe_windows

FIELDS = ("factor_id", "name_cn", "category", "subcategory", "definition", "formula_expr",
          "calc_expr", "coverage", "link_original", "data_source")


def record(factor_id: str, calc_expr: str, **overrides) -> dict:
    base = {key: "" for key in FIELDS}
    base.update({"factor_id": factor_id, "name_cn": factor_id.split(":", 1)[-1],
                 "definition": "测试用因子", "coverage": "沪深300", "calc_expr": calc_expr,
                 "data_source": "本库行情"})
    base.update(overrides)
    return base


def write_dictionary(path: Path, records: list[dict]) -> Path:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(FIELDS))
        writer.writeheader()
        writer.writerows(records)
    return path


def test_safe_windows_survives_broken_expression():
    assert safe_windows("ts_std(returns, 20) * sqrt(252)") == [20]
    assert safe_windows("sum(k=1..16, w_k * f_k)") == []
    assert safe_windows("") == []


def test_render_view_contains_three_columns(tmp_path: Path):
    dictionary = write_dictionary(tmp_path / "dictionary.csv", [
        record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)"),
        record("HM:TURNOVER_20", "ts_mean(turn, 20)"),
        record("HM:NEW_ML", "dl_predict(model=GRU)"),
        record("HM:NEW_OP", "ts_whatever(close, 20)"),
        record("HM:NO_EXPR", ""),
    ])
    out = tmp_path / "view.html"
    result = render_view(dictionary, tmp_path / "bundles", out)

    assert result["records"] == 5 and result["compiled"] == 2
    assert Path(result["out"]).exists()
    page = Path(result["out"]).read_text(encoding="utf-8")

    # 三栏都在
    assert "① 我们库里原来的样子" in page
    assert "② 编译器做的事" in page
    assert "③ 对方读到的样子" in page
    # 已编译：给出字段落底、参数、产物代码
    assert "returns" in page and "→" in page and "close" in page
    assert "windows=[20]" in page
    assert "def compute(panel" in page
    # 阻断：给出待办归属，且不假装有产物

    assert "dl_predict" in page and "ts_whatever" in page and "未生成产物" in page
    assert page.count("<details class='card'") == 5


def test_render_view_shows_verification_when_state_has_it(tmp_path: Path):
    dictionary = write_dictionary(tmp_path / "dictionary.csv",
                                  [record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)")])
    bundles = tmp_path / "bundles"
    bundles.mkdir()
    (bundles / "_state.json").write_text(json.dumps({
        "factors": {"HM:VOL_20": {"status": "COMPILED", "verify": {
            "parity": {"status": "passed", "common_valid": 530302, "max_abs_diff": 0.0},
            "unit_tests": {"status": "passed"},
        }}}}, ensure_ascii=False), encoding="utf-8")
    result = render_view(dictionary, bundles, tmp_path / "v.html")
    page = Path(result["out"]).read_text(encoding="utf-8")
    assert "与引擎逐点一致: passed" in page and "530,302" in page
    assert result["ready"] == 1, "验证通过的条数要能被上层读到"


def test_labels_state_facts_not_judgements(tmp_path: Path):
    """标签只能说「缺什么/哪一步没过」，不能替因子下性质判断（曾把另类/跨资产因子写成「模型型」）。"""
    dictionary = write_dictionary(tmp_path / "dictionary.csv", [
        record("HM:NEWS_JUMP", "fama_macbeth(x)", category="风险", subcategory="另类"),
        record("HM:DIV_STABILITY", "count(dividend, 3y) / 3", category="盈利质量", subcategory="分红"),
    ])
    page = Path(render_view(dictionary, tmp_path / "b", tmp_path / "v.html")["out"]).read_text(encoding="utf-8")
    for banned in ("模型型", "不是单因子表达式", "写法不符合表达式语法"):
        assert banned not in page, f"标签不该出现自创说法：{banned}"
    assert "算子未注册" not in page and "表达式读不了" not in page, "内部状态码措辞不再对外出现"
    assert "等待数据 (1)" in page and "dividend_events_y0" in page and "756 个交易日" not in page
    assert "字典类别：" in page and "风险 / 另类" in page, "性质要照录字典口径"


def test_filter_buttons_use_displayed_labels(tmp_path: Path):
    """筛选按钮必须用"页面上显示的口径"，不能再用内部状态码措辞（曾出现「算子未注册 (7)」）。"""
    import re as _re
    dictionary = write_dictionary(tmp_path / "dictionary.csv", [
        record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)"),
        record("HM:NEW_ML", "dl_predict(model=GRU)"),
        record("HM:NO_EXPR", ""),
    ])
    page = Path(render_view(dictionary, tmp_path / "b", tmp_path / "v.html")["out"]).read_text(encoding="utf-8")
    assert "算子未注册 (" not in page and "表达式读不了 (" not in page
    assert "等待数据 (1)" in page
    assert _re.findall(r"<button data-label='([^']+)'", page) == ["没有公式", "等待数据", "可编译"]
    assert _re.findall(r"<details class='card' data-label='([^']+)'", page) == ["可编译", "等待数据", "没有公式"]
    assert "BLOCKED_" not in page and "READY" not in page


def test_formula_export(tmp_path):
    records = [record("HM:A", "count(dividend, 3y) / 3"), record("HM:B", "delay(holders, report=1)"),
               record("HM:C", "stddev(surprise, n)"), record("HM:D", "dl_predict(model=GRU)"),
               record("HM:E", "sum(k=1..16, w_k * f_k)"), record("HM:F", "resid(sentiment ~ 415 个公司特征)")]
    result = render_view(write_dictionary(tmp_path / "d.csv", records), tmp_path / "b")
    page = Path(result["out"]).read_text()
    data = json.loads(page.split('id="formulas">')[1].split('</script>')[0])
    assert len(data) == 6 and all(x["tree"] for x in data)
    assert [i for i,x in enumerate(data) if x["status"]=="可编译"] == [0,1,4]
    assert data[0]["tree"]["args"][0]["args"][1] == {"years": 3}
    assert data[1]["tree"]["kwargs"] == {"report": 1}
    assert data[2]["tree"]["args"][1] == {"parameter": "n"}
    assert data[3]["tree"]["kwargs"]["model"] == {"name": "GRU"}
    assert data[4]["tree"]["end"] == 16 and data[5]["tree"]["feature_count"] == 415


def test_back_link_only_when_published(tmp_path: Path):
    dictionary = write_dictionary(tmp_path / "dictionary.csv",
                                  [record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)")])
    local = Path(render_view(dictionary, tmp_path / "b", tmp_path / "local.html")["out"]).read_text(encoding="utf-8")
    assert "回到因子字典" not in local, "本地视图不该有站点链接"
    published = Path(render_view(dictionary, tmp_path / "b", tmp_path / "pub.html",
                                 back_url="../index.html")["out"]).read_text(encoding="utf-8")
    assert 'href="../index.html"' in published and "回到因子字典" in published


def test_page_is_self_contained(tmp_path: Path):
    dictionary = write_dictionary(tmp_path / "dictionary.csv",
                                  [record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)")])
    page = Path(render_view(dictionary, tmp_path / "b", tmp_path / "v.html")["out"]).read_text(encoding="utf-8")
    assert "<style>" in page and "<script>" in page
    assert "http://" not in page and "https://" not in page, "不能引用外部资源，要能离线发给别人"
    assert "/Users/" not in page and "/home/" not in page, "页面可能被分享/发布，不能出现本机绝对路径"