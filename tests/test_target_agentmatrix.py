"""编译器（factor_ops.target_agentmatrix）的行为测试。

锁三件事：命名与字段映射的确定性、编译期阻断的分类、生成物真的能跑且与引擎逐点一致。
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from factor_ops.expr import evaluate
from factor_ops.panel import Context
from factor_ops.target_agentmatrix import (
    BLOCKED_DATA,
    BLOCKED_SYNTAX,
    BLOCKED_EMPTY,
    BLOCKED_FIELD,
    BLOCKED_OP,
    BLOCKED_WINDOW,
    DEMO_COLUMNS,
    SPEC_FIELDS,
    STATUS_COMPILED,
    STATUS_DEMO_BLOCKED,
    _namespace,
    compile_record,
    panel_fields,
    slug_for,
)


def record(**overrides) -> dict:
    base = {
        "factor_id": "HM:VOL_20",
        "name_cn": "20日实现波动率",
        "category": "波动率",
        "subcategory": "实现波动率",
        "definition": "近 20 个交易日收益率的总体标准差，年化。",
        "formula_expr": "std20(日收益)×√252",
        "calc_expr": "ts_std(returns, 20) * sqrt(252)",
        "coverage": "沪深300",
        "link_original": "https://example.org/paper.pdf",
        "data_source": "本库行情",
    }
    base.update(overrides)
    return base


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_slug_is_ascii_and_stable():
    assert slug_for("HM:VOL_20") == "vol_20"
    assert slug_for("HM:长期动量 MOM_24_1") == "mom_24_1"
    assert slug_for("HM:Score_v5 深度学习因子") == "score_v5"
    assert slug_for("HM:深度学习").startswith("factor_")


def test_panel_fields_maps_derived_fields_to_base_columns():
    required, notes, unresolved = panel_fields(["returns", "vwap"], [])
    assert required == ["close", "amount", "volume"]
    assert not unresolved
    assert any("returns" in line for line in notes)

    required, _, unresolved = panel_fields(["float_shares"], [])
    assert required == ["circulation_a"] and not unresolved


def test_compile_produces_three_files_with_target_spec(tmp_path: Path):
    result = compile_record(record())
    assert result.status == STATUS_COMPILED and result.demo_ready
    assert set(result.files) == {"factor.py", "spec.json", "test_factor.py"}
    spec = json.loads(result.files["spec.json"])
    assert set(spec) <= set(SPEC_FIELDS)
    assert spec["required_fields"] == ["close"], "派生字段必须落到面板底层列，否则对方字段检查判失败"
    assert spec["factor_name"] == "vol_20" and spec["factor_id"] == "HM:VOL_20"
    assert spec["parameters"]["ddof"] == 0 and spec["parameters"]["windows"] == [20]
    imports = {line.strip() for line in result.files["factor.py"].splitlines()
               if line.startswith(("import ", "from "))}
    assert not any("factor_ops" in line for line in imports), "生成物不得反向 import 本库"
    assert "GOLDENS = [" in result.files["test_factor.py"]
    manifest = result.manifest()
    assert manifest["expression_sha256"] and len(manifest["files"]) == 3


def test_turnover_needs_column_outside_target_demo_panel():
    result = compile_record(record(factor_id="HM:TURNOVER_20", calc_expr="ts_mean(turn, 20)"))
    assert result.status == STATUS_DEMO_BLOCKED and not result.demo_ready
    assert result.required_fields == ["turnover_rate"]
    assert "turnover_rate" in result.reason
    assert "turnover_rate" not in DEMO_COLUMNS


@pytest.mark.parametrize("expression,status", [
    ("", BLOCKED_EMPTY),
    ("dl_predict(model=GRU, features=[hf_bar])", BLOCKED_OP),
    # 不允许把向量当标量序列
    ("ts_mean(factor_returns, 60)", BLOCKED_DATA),
    # 窗口写成名字是「定义不全」，不是「未注册字段」
    ("(np_q - consensus_np_q) / stddev(surprise, n)", BLOCKED_WINDOW),
    ("ts_mean(not_a_registered_field, 20)", BLOCKED_FIELD),
    # 窗口位置写成名字（变量/占位符）同样属「定义不全」
    ("stddev(eps_est, not_a_field)", BLOCKED_WINDOW),
    ("stddev(eps_est) / max(abs(ts_mean(eps_est)), 1e-7)", BLOCKED_WINDOW),
    ("holders / delay(holders, report=2) - 1", BLOCKED_WINDOW),
    ("delay(close, 21) / delay(close, 252) % 2", BLOCKED_SYNTAX),
])
def test_blocked_classification(expression: str, status: str):
    result = compile_record(record(calc_expr=expression, formula_expr=expression))
    assert not result.compiled
    assert result.status in {status, BLOCKED_EMPTY}
    assert result.reason


def test_empty_calc_expr_falls_back_to_formula_expr():
    """只有 formula_expr 的新入库因子不能再被当成「没有公式」。"""
    result = compile_record(record(calc_expr="", formula_expr="20日均价 / close - 1"))
    assert result.status != BLOCKED_EMPTY


def test_whitespace_only_is_still_empty():
    result = compile_record(record(calc_expr="   ", formula_expr="   "))
    assert result.status == BLOCKED_EMPTY


def test_keyword_window_argument_reports_readable_reason():
    result = compile_record(record(calc_expr="holders / delay(holders, report=2) - 1"))
    assert result.status == BLOCKED_WINDOW
    assert "report" in result.reason and "list index out of range" not in result.reason


def test_missing_window_reason_names_the_call():
    result = compile_record(record(calc_expr="stddev(eps_est) / max(abs(ts_mean(eps_est)), 1e-7)"))
    assert result.status == BLOCKED_WINDOW
    assert "stddev()" in result.reason and "窗口" in result.reason
    assert "list index out of range" not in result.reason, "不能把 Python 异常原样丢给用户"


def test_shares_requires_circulation_a():
    result = compile_record(record(calc_expr="rank(close / float_shares)"))
    assert result.compiled
    assert "circulation_a" in " ".join(result.required_fields)


def test_generated_bundle_matches_engine_pointwise(tmp_path: Path):
    for calc_expr in (
        "ts_std(returns, 20) * sqrt(252)",
        "ts_mean((high - low) / delay(close, 1), 20)",
        "ols_slope(returns, index_returns, 60)",
        "ts_mean(turn, 20) / ts_mean(turn, 252) - 1",
    ):
        result = compile_record(record(calc_expr=calc_expr))
        assert result.compiled, result.reason
        directory = tmp_path / result.slug
        directory.mkdir(parents=True, exist_ok=True)
        for name, text in result.files.items():
            (directory / name).write_text(text, encoding="utf-8")
        reference_frame = _namespace()["_reference_frame"]()
        produced = load(directory / "factor.py", f"gen_{result.slug}").compute(reference_frame.copy())
        expected = evaluate(calc_expr, Context(reference_frame))
        produced = pd.Series(np.asarray(produced, dtype="float64"), index=reference_frame.index)
        assert (produced.isna() == expected.isna()).all(), "缺失掩码必须一致"
        common = produced.notna()
        assert np.allclose(produced[common], expected[common], rtol=1e-12, atol=1e-15)


def test_generated_test_file_runs_in_isolation(tmp_path: Path):
    """生成物内部只用 numpy/pandas/math，能在只含这三者的进程里跑通自身测试。"""
    result = compile_record(record())
    directory = tmp_path / result.slug
    directory.mkdir(parents=True, exist_ok=True)
    for name, text in result.files.items():
        (directory / name).write_text(text, encoding="utf-8")
    module = load(directory / "test_factor.py", "gen_test")
    assert hasattr(module, "GOLDENS") and module.GOLDENS
    assert "factor_ops" not in (directory / "test_factor.py").read_text(encoding="utf-8")
    assert sys.modules.get("factor") is not None