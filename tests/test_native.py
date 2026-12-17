"""原生目标层：公式降到目标词汇、生成产物、再用目标算子本体验证。"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from factor_ops import native, upstream
from factor_ops.native_verify import check_parity, verify_bundle, with_engine_aliases

pytestmark = pytest.mark.skipif(not upstream.status()["available"],
                                reason="上游 checkout 未初始化（git submodule update --init）")


def record(expression: str, factor_id: str = "HM:TEST") -> dict:
    return {"factor_id": factor_id, "calc_expr": expression}


@pytest.mark.parametrize("expression, expected", [
    ("ts_mean(close, 20)", "MEAN(CLOSE, 20)"),
    ("avg(volume, 5)", "((VOLUME + (VOLUME - DELTA(VOLUME, 4))) / 2)"),
    ("stddev(returns, 60)", "STD(RETURNS, 60)"),
    ("ts_std(turn, 20)", "STD(TURNOVER_RATE, 20)"),
    ("rank(returns)", "RANK(RETURNS)"),
    ("ts_rank(volume, 60)", "TS_RANK(VOLUME, 60)"),
    ("delta(close, 5)", "DELTA(CLOSE, 5)"),
    ("correlation(returns, volume, 20)", "CORR(RETURNS, VOLUME, 20)"),
    ("ols_slope(returns, index_returns, 60)", "REGBETA(RETURNS, INDEX_RETURNS, 60)"),
    ("log(close)", "LOG(CLOSE)"),
])
def test_lowers_to_target_vocabulary(expression, expected):
    result = native.to_native(expression)
    assert result.status == native.STATUS_OK
    assert result.formula == expected


def test_delay_is_expanded_through_delta():
    result = native.to_native("delay(close, 21)")
    assert result.status == native.STATUS_OK
    assert result.formula == "((CLOSE) - DELTA(CLOSE, 21))"
    assert any("DELTA" in note for note in result.notes)


def test_delay_values_equal_true_lag():
    bundle = native.compile_record(record("delay(close, 3) / close - 1"))
    assert bundle.compiled
    panel = upstream.demo_panel()
    values = pd.Series(_compute(bundle.files, panel), index=panel.index)
    expected = (panel.sort_values(["code", "date"]).groupby("code")["close"].shift(3) /
                panel.sort_values(["code", "date"])["close"] - 1).reindex(panel.index)
    np.testing.assert_allclose(values.to_numpy(), expected.to_numpy(), rtol=1e-12, equal_nan=True)


def _compute(files: dict, panel: pd.DataFrame, tmp=Path("/tmp")):
    import importlib.util
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        for name, text in files.items():
            (base / name).write_text(text, encoding="utf-8")
        spec = importlib.util.spec_from_file_location("bundle_factor", base / "factor.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.compute(panel)


@pytest.mark.parametrize("expression, status, missing", [
    # 缺缺口时上报的是**目标侧**的算子名（可操作），不是本库的内部名字
    ("zscore(np_ttm)", native.STATUS_OP, ["ZSCORE"]),
    ("max(close, open)", native.STATUS_OP, ["MAX2"]),
    ("ts_median(close, 20)", native.STATUS_OP, ["TS_MEDIAN"]),
    ("stddev(eps_est)", native.STATUS_OP, ["VECTOR_STD"]),
    ("stddev(returns, n)", native.STATUS_WINDOW, []),
    ("mystery_field / close", native.STATUS_FIELDS, ["mystery_field"]),
    ("", native.STATUS_EMPTY, []),
])
def test_blocks_are_classified_not_swallowed(expression, status, missing):
    result = native.to_native(expression)
    assert result.status == status
    assert result.missing == missing
    assert result.formula is None or status == native.STATUS_OP


def test_registered_field_keeps_target_column_name():
    result = native.to_native("np_ttm / equity")
    assert result.status == native.STATUS_OK
    assert result.formula == "(NP_TTM / EQUITY)"
    assert set(native.required_columns("np_ttm / equity")) == {"np_ttm", "equity"}


def test_vwap_needs_underlying_columns():
    assert native.required_columns("ts_mean(vwap, 20)") == ["amount", "volume"]


def test_bundle_has_three_files_and_matches_target_compiler():
    bundle = native.compile_record(record("ts_std(returns, 20) * sqrt(252)", "HM:VOL_20"))
    assert bundle.status == native.STATUS_OK
    assert set(bundle.files) == {"factor.py", "spec.json", "test_factor.py"}
    spec = json.loads(bundle.files["spec.json"])
    assert spec["required_fields"] == ["returns"]
    assert spec["metadata"]["native_formula"] == "(STD(RETURNS, 20) * ((252) ^ 0.5))"
    assert spec["metadata"]["upstream_commit"] == upstream.commit()
    assert "factor_ops" not in bundle.files["factor.py"]  # 生成物不反向依赖本库


def test_bundle_computes_and_parity_passes(tmp_path):
    bundle = native.compile_record(record("ts_corr(returns, volume, 20)", "HM:CORR_20"))
    directory = tmp_path / bundle.slug
    directory.mkdir()
    for name, text in bundle.files.items():
        (directory / name).write_text(text, encoding="utf-8")
    parity = check_parity(directory, "ts_corr(returns, volume, 20)")
    assert parity["status"] == "passed", parity
    assert parity["max_rel_diff"] < 1e-10


def test_parity_reports_mask_difference_instead_of_hiding_it():
    """目标 REGBETA 允许窗内少量缺失，本库要求满窗：这是差异，不是容差问题。"""
    bundle = native.compile_record(record("ols_slope(returns, index_returns, 252)", "HM:BETA_252"))
    directory = Path("build") / "native_bundles" / bundle.slug
    if not (directory / "factor.py").exists():
        pytest.skip("先跑 tools/native_sync.py 生成产物")
    parity = check_parity(directory, "ols_slope(returns, index_returns, 252)")
    assert parity["status"] in {"passed", "mismatch_mask"}
    if parity["status"] == "mismatch_mask":
        assert parity["mask_only"] is True and parity["max_rel_diff"] < 1e-9


def test_engine_alias_does_not_change_numbers():
    panel = pd.DataFrame({
        "date": pd.bdate_range("2021-01-01", periods=6), "code": "A",
        "close": [10, 11, 12, 13, 14, 15], "turnover_rate": [0.1] * 6,
    })
    aliased = with_engine_aliases(panel)
    assert "turn" in aliased and aliased["turn"].iloc[0] == 0.1
    assert aliased["close"].tolist() == panel["close"].tolist()
    assert "returns" in aliased


def test_upstream_validator_runs_the_real_script(tmp_path):
    bundle = native.compile_record(record("ts_mean(close, 5)", "HM:MA_5"))
    directory = tmp_path / bundle.slug
    directory.mkdir()
    for name, text in bundle.files.items():
        (directory / name).write_text(text, encoding="utf-8")
    payload = verify_bundle(directory, "ts_mean(close, 5)")
    assert payload["status"] == "passed", payload
    assert payload["upstream_validator"]["checks"]
    assert payload["upstream_validator"]["evaluation"]["non_null_count"] > 0


def test_generated_test_file_passes_in_repo(tmp_path):
    bundle = native.compile_record(record("ts_max(close, 10) / close - 1", "HM:POS_10"))
    directory = tmp_path / bundle.slug
    directory.mkdir()
    for name, text in bundle.files.items():
        (directory / name).write_text(text, encoding="utf-8")
    env = {"PYTHONPATH": str(upstream.locate()), "PATH": "/usr/bin:/bin"}
    result = subprocess.run([sys.executable, "test_factor.py"], cwd=directory,
                            capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stderr[-400:]


def test_cli_writes_report_and_respects_require_complete(tmp_path):
    dictionary = tmp_path / "input.csv"
    dictionary.write_text('factor_id,calc_expr\nHM:A,"ts_mean(close, 5)"\nHM:B,zscore(np_ttm)\n',
                          encoding="utf-8")
    tool = Path(__file__).resolve().parents[1] / "tools" / "native_sync.py"
    out = tmp_path / "run"
    strict = subprocess.run([sys.executable, str(tool), "--dictionary", str(dictionary),
                             "--out", str(out), "--compile-only", "--require-complete"],
                            capture_output=True, text=True)
    assert strict.returncode == 1  # 还有一条没进目标词汇，严格模式必须失败
    report = json.loads((out / "native_report.json").read_text(encoding="utf-8"))
    assert report["counts"]["NATIVE_OK"] == 1
    assert report["counts"]["BLOCKED_UPSTREAM_OP"] == 1
    assert report["operator_gaps"]["ZSCORE"] == ["HM:B"]

    dictionary.write_text('factor_id,calc_expr\nHM:C,"ts_mean(close, 5)"\n', encoding="utf-8")
    ok = subprocess.run([sys.executable, str(tool), "--dictionary", str(dictionary),
                         "--out", str(tmp_path / "run2"), "--compile-only", "--require-complete"],
                        capture_output=True, text=True)
    assert ok.returncode == 0, ok.stderr[-300:]


def test_view_shows_native_column(tmp_path):
    from factor_ops.target_view import load_native, render_view

    dictionary = tmp_path / "dictionary.csv"
    dictionary.write_text('factor_id,name_cn,calc_expr\nHM:VOL_20,20日波动率,"ts_std(returns, 20)"\n',
                          encoding="utf-8")
    bundles = tmp_path / "bundles"
    bundles.mkdir()
    (bundles / "_state.json").write_text(json.dumps({"factors": {}}), encoding="utf-8")
    report = tmp_path / "native_report.json"
    report.write_text(json.dumps({"entries": [{
        "factor_id": "HM:VOL_20", "status": "NATIVE_VERIFIED",
        "expression": "ts_std(returns, 20)", "native_formula": "STD(RETURNS, 20)",
        "required_fields": ["returns"], "missing": [], "reason": "",
        "verification": {
            "compute": {"status": "passed"},
            "parity": {"status": "passed", "common_points": 2500, "mask_mismatch": 0},
            "upstream_validator": {"status": "passed", "evaluation": {
                "rank_ic_mean": 0.0144, "rank_ic_ir": 0.038, "coverage_ratio": 0.938,
                "cross_section_count": 320}},
        }}]}, ensure_ascii=False), encoding="utf-8")

    assert load_native(tmp_path / "missing.json") == {}
    out = tmp_path / "view.html"
    render_view(dictionary, bundles, out, native_report=report)
    page = out.read_text(encoding="utf-8")
    assert "原生通道" in page and "④ 目标自己的算子库" in page
    assert "STD(RETURNS, 20)" in page and "原生·已过目标验证器" in page
    assert "1 条（100.0%）" in page
    assert str(tmp_path) not in page  # 页面可被发布，不能泄露本机绝对路径
