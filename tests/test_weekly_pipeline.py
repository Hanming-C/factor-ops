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
