"""每周流水线：增量检测、阶段失败要能说清楚、端到端一条命令跑通。"""
from __future__ import annotations

import csv
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "src"))

from factor_ops import upstream  # noqa: E402


def load_pipeline():
    spec = importlib.util.spec_from_file_location("weekly_pipeline", ROOT / "tools" / "weekly_pipeline.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_fingerprint_tracks_expression_changes():
    pipeline = load_pipeline()
    base = {"factor_id": "HM:A", "calc_expr": "ts_mean(close, 20)", "name_cn": "均线"}
    same = dict(base)
    edited = dict(base, calc_expr="ts_mean(close, 60)")
    assert pipeline.fingerprint(base) == pipeline.fingerprint(same)
    assert pipeline.fingerprint(base) != pipeline.fingerprint(edited)


def test_diff_snapshot_reports_added_changed_removed():
    pipeline = load_pipeline()
    delta = pipeline.diff_snapshot({"a": "1", "b": "1", "c": "1"}, {"b": "2", "c": "1", "d": "1"})
    assert delta == {"added": ["d"], "changed": ["b"], "removed": ["a"]}


def test_stage_failure_names_the_stage():
    pipeline = load_pipeline()
    with pytest.raises(pipeline.StageFailed) as failure:
        pipeline.run([sys.executable, "-c", "import sys; sys.exit(3)"], "原生编译与验证")
    assert failure.value.stage == "原生编译与验证"
    assert "退出码 3" in failure.value.detail


def test_summary_lists_gaps_and_open_questions():
    pipeline = load_pipeline()
    report = {"counts": {"BLOCKED_MODEL": 7, "NATIVE_DATA": 24, "NATIVE_MISMATCH": 1},
              "with_formula": 62, "native_compiled": 43, "native_verified": 17,
              "operator_gaps": {"ZSCORE": ["HM:X"]}}
    text = pipeline.summary_text({"added": ["HM:Y"], "changed": [], "removed": []},
                                 report, {"原生编译与验证": "17/62"}, {"factor-ops": "abc123"},
                                 {"waiting": 25, "fields": 70, "without_contract": []})
    assert "ZSCORE×1" in text and "需模型/映射实现" in text and "拍板" in text
    assert "factor-ops → abc123" in text and "HM:Y" in text
    assert "取数清单：25 条、70 列" in text


def test_data_needs_lists_columns_with_contracts(tmp_path):
    """取数清单要能自动生成：按列一份、按因子一份，口径取自字段契约。"""
    pipeline = load_pipeline()
    report = {"entries": [
        {"factor_id": "HM:BP", "status": "NATIVE_DATA", "native_formula": "(EQUITY / CAP)",
         "required_fields": ["cap", "equity"], "reason": "目标 demo 面板没有这些列"},
        {"factor_id": "HM:VOL_20", "status": "NATIVE_VERIFIED", "native_formula": "STD(RETURNS, 20)",
         "required_fields": ["returns"], "reason": ""},
    ]}
    needs = pipeline.write_data_needs(report, tmp_path)
    assert needs == {"waiting": 1, "fields": 2, "without_contract": []}
    by_column = (tmp_path / "data_needs_by_column.csv").read_text(encoding="utf-8-sig")
    assert "cap" in by_column and "总市值" in by_column and "equity" in by_column
    by_factor = (tmp_path / "data_needs_by_factor.csv").read_text(encoding="utf-8-sig")
    assert "HM:BP" in by_factor and "HM:VOL_20" not in by_factor
    payload = json.loads((tmp_path / "data_needs.json").read_text(encoding="utf-8"))
    assert payload["fields"]["cap"]["factors"] == ["HM:BP"]


def test_gap_worklist_splits_covered_and_unresolved():
    """补丁盖住的和没盖住的必须分开：没盖住的要报未完成，不能搁置。"""
    pipeline = load_pipeline()
    base = {"operator_gaps": {"ZSCORE": ["HM:X"], "SKEWOPS": ["HM:Y"]}, "entries": []}
    patched = {"operator_gaps": {"SKEWOPS": ["HM:Y"]}, "entries": [
        {"factor_id": "HM:M", "status": "BLOCKED_MODEL", "reason": "需要模型实现"},
        {"factor_id": "HM:V", "status": "NATIVE_VERIFIED", "reason": ""},
    ], "upstream": {"commit": "64c063a7479c"}}
    records = {"HM:Y": {"calc_expr": "skewops(close, 20)", "definition": "三阶矩",
                        "link_original": "https://example.org/paper"}}
    worklist = pipeline.gap_worklist(base, patched, records)
    assert [item["operator"] for item in worklist["covered_by_patch"]] == ["ZSCORE"]
    assert [item["operator"] for item in worklist["unresolved"]] == ["SKEWOPS"]
    assert worklist["decision_pending"][0]["factor_id"] == "HM:M"
    source = worklist["unresolved"][0]["sources"][0]
    assert source["definition"] == "三阶矩" and source["document"].endswith("paper")

    markdown = pipeline.worklist_markdown(worklist, patched)
    assert "必须补进算子库" in markdown and "`SKEWOPS`" in markdown
    assert "三阶矩" in markdown and "64c063a7479c" in markdown


def test_avg_lowers_through_delta():
    """期初期末均值用差分恒等展开，n=1 就是原值。"""
    from factor_ops import native
    assert native.NATIVE_EXT_OPS  # 表非空，防止误删
    result = native.to_native("avg(equity, 4)")
    assert result.formula == "((EQUITY + (EQUITY - DELTA(EQUITY, 3))) / 2)"
    assert native.to_native("avg(equity, 1)").formula == "EQUITY"


def test_patch_environment_is_reproducible(tmp_path):
    """含补丁环境必须是从锁定的上游 + 我们的补丁现搭的，且不动子模块。"""
    pipeline = load_pipeline()
    from factor_ops import upstream as upstream_module

    before = upstream_module.commit()
    root = pipeline.with_patch_environment(tmp_path)
    assert (root / "research_core" / "factor_lab" / "operators_ext.py").is_file()
    assert upstream_module.commit() == before  # 子模块没被碰
    probe = subprocess.run([sys.executable, "-c",
                            "import sys; sys.path.insert(0, '.');"
                            "from research_core.factor_lab.formula_compiler import compile_formula;"
                            "from research_core.factor_lab.operators_ext import ts_median;"
                            "print('ok')"],
                           cwd=root, capture_output=True, text=True)
    assert probe.returncode == 0, probe.stderr[-300:]


def test_summary_flags_unresolved_operators():
    pipeline = load_pipeline()
    report = {"counts": {}, "with_formula": 62, "native_compiled": 43, "native_verified": 17,
              "operator_gaps": {"NEWOP": ["HM:Z"]}}
    patched = {"native_compiled": 53, "native_verified": 20}
    line = pipeline.summary_text({"added": [], "changed": [], "removed": []}, report, {}, {},
                                 {"waiting": 0, "fields": 0}, patched, ["NEWOP"])
    assert "含算子补丁后：53 条进目标词汇、20 条过目标验证器" in line
    assert "必须补进算子库" in line and "NEWOP" in line


pytestmark_upstream = pytest.mark.skipif(not upstream.status()["available"],
                                         reason="上游 checkout 未初始化")


@pytest.mark.skipif(not upstream.status()["available"], reason="上游 checkout 未初始化")
def test_pipeline_runs_end_to_end_and_is_incremental(tmp_path):
    dictionary = tmp_path / "dictionary.csv"
    with dictionary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["factor_id", "name_cn", "calc_expr", "category"])
        writer.writerow(["HM:MA_20", "20日均线", "ts_mean(close, 20)", "量价"])
        writer.writerow(["HM:Z", "待补算子", "zscore(np_ttm)", "财务"])
    state = tmp_path / "state.json"
    command = [sys.executable, str(ROOT / "tools" / "weekly_pipeline.py"),
               "--dictionary", str(dictionary), "--state", str(state),
               "--self-bundles", str(tmp_path / "self"), "--native-bundles", str(tmp_path / "native"),
               "--archive-dir", str(tmp_path / "archive")]
    first = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    assert first.returncode == 0, first.stdout[-800:] + first.stderr[-800:]
    payload = json.loads(first.stdout.split("\n\n")[0])
    assert payload["delta"]["added"] == 2
    summary = (tmp_path / "native" / "weekly_summary.txt").read_text(encoding="utf-8")
    assert "ZSCORE×1" in summary
    assert (tmp_path / "archive" / "native_report.json").is_file()
    archived = sorted(p.name for p in (tmp_path / "archive" / "bundles").iterdir())
    assert archived == ["ma_20"]  # zscore 那条被阻断，不该产生产物
    assert (tmp_path / "archive" / "bundles" / "ma_20" / "factor.py").is_file()

    second = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    assert second.returncode == 0
    assert json.loads(second.stdout.split("\n\n")[0])["delta"] == {"added": 0, "changed": 0, "removed": 0}
    saved = json.loads(state.read_text(encoding="utf-8"))
    assert sorted(saved["factors"]) == ["HM:MA_20", "HM:Z"]
    assert saved["upstream_commit"] and saved["last_counts"]


@pytest.mark.skipif(not upstream.status()["available"], reason="上游 checkout 未初始化")
def test_pipeline_fails_loudly_when_dictionary_missing(tmp_path):
    command = [sys.executable, str(ROOT / "tools" / "weekly_pipeline.py"),
               "--dictionary", str(tmp_path / "nope.csv"), "--state", str(tmp_path / "s.json"),
               "--self-bundles", str(tmp_path / "self"), "--native-bundles", str(tmp_path / "native"),
               "--archive-dir", str(tmp_path / "archive")]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    assert result.returncode != 0
    assert "没有字典" in (result.stdout + result.stderr)
