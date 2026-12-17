"""行业口径分类（factor_ops.notation）的行为测试。

锁住：模型/文本类 → "应离线落成字段"（不是"缺算子"）；纯记法 → "可转写"并给出标准写法；
未知算子 → "未注册算子"（Qlib 官方术语）。
"""
from __future__ import annotations

from factor_ops.notation import (
    CATEGORY_COMPOSITE,
    CATEGORY_INCOMPLETE,
    CATEGORY_NOTATION,
    CATEGORY_OFFLINE_FIELD,
    CATEGORY_UNREGISTERED_OP,
    classify,
)


def test_time_unit_notation_is_translatable():
    verdict = classify("count(dividend, 3y) / 3")
    assert verdict.category == CATEGORY_NOTATION
    assert "756" in verdict.standard_form and "ts_sum" in verdict.standard_form


def test_report_period_notation_points_to_point_in_time_or_new_op():
    verdict = classify("holders / delay(holders, report=1) - 1")
    assert verdict.category == CATEGORY_NOTATION
    assert "$$field" in verdict.standard_form and "delay_q" in verdict.standard_form


def test_peer_group_notation_asks_for_explicit_group():
    verdict = classify("industry_median((cfo_ttm + rd_ttm) / ta, peers=25)")
    assert verdict.category == CATEGORY_NOTATION
    assert "group_median" in verdict.standard_form


def test_model_ops_are_offline_fields_not_missing_operators():
    for expression in ('industry_mean(llm_tag(report_text, "capacity_cycle"), industry)',
                       "dl_predict(model=score_v5, features=[price_volume])",
                       "map_to_equity(pca(bond_features_26))"):
        verdict = classify(expression)
        assert verdict.category == CATEGORY_OFFLINE_FIELD, expression
        assert "离线" in verdict.standard_form


def test_composite_sum_is_not_a_single_factor():
    verdict = classify("sum(k=1..16, w_k * f_k)")
    assert verdict.category == CATEGORY_COMPOSITE
    assert "权重" in verdict.standard_form


def test_regression_form_needs_registered_operator():
    verdict = classify("resid(sentiment ~ 415 个公司特征)")
    assert verdict.category in (CATEGORY_COMPOSITE, CATEGORY_INCOMPLETE) or "Resi" in verdict.standard_form


def test_unknown_plain_operator_is_unregistered():
    verdict = classify("ts_whatever(close, 20)", unknown_ops=["ts_whatever"])
    assert verdict.category == CATEGORY_UNREGISTERED_OP
    assert "custom_ops" in verdict.standard_form
