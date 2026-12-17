"""增量同步（factor_ops.target_sync）测试：以后新因子自动入库靠这些行为兜住。

不跑真实面板（parity 由 target_verify 的测试覆盖），这里只锁状态机：
增量、幂等、变更、阻断分类、库侧升级、失效保留、重名、重复检测。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from factor_ops.target_sync import (
    ACTION_CHANGED,
    ACTION_NEW,
    ACTION_RETIRED,
    ACTION_UNCHANGED,
    fingerprint,
    load_state,
    resolve_slugs,
    sync,
)

FIELDS = ("factor_id", "name_cn", "category", "subcategory", "definition", "formula_expr",
          "calc_expr", "coverage", "link_original", "data_source")


def record(factor_id: str, calc_expr: str, **overrides) -> dict:
    base = {key: "" for key in FIELDS}
    base.update({"factor_id": factor_id, "name_cn": factor_id.split(":", 1)[-1],
                 "calc_expr": calc_expr, "definition": "测试用因子", "coverage": "沪深300"})
    base.update(overrides)
    return base


def bundle_hashes(directory: Path) -> dict:
    return {name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
            for name in ("factor.py", "spec.json", "test_factor.py")}


def test_fingerprint_tracks_expression_and_metadata():
    base = record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)")
    same = record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)")
    assert fingerprint(base) == fingerprint(same)
    assert fingerprint(base) != fingerprint(record("HM:VOL_20", "ts_std(returns, 60) * sqrt(252)"))
    assert fingerprint(base) != fingerprint(record("HM:VOL_61", "ts_std(returns, 20) * sqrt(252)"))
    assert fingerprint(base) != fingerprint({**base, "name_cn": "改名了"})


def test_slug_collision_gets_stable_suffix():
    records = [record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)"),
               record("HM:Vol 20", "ts_std(returns, 20) * sqrt(252)")]
    mapping, taken = resolve_slugs(records, {"slug_index": {}})
    assert mapping["HM:VOL_20"] == "vol_20"
    assert mapping["HM:Vol 20"].startswith("vol_20_") and len(mapping["HM:Vol 20"]) == len("vol_20_") + 6
    again, _ = resolve_slugs(records, {"slug_index": taken})
    assert again == mapping, "重名解析必须稳定，不能每次换目录名"
    only_second, _ = resolve_slugs([records[1]], {"slug_index": taken})
    assert only_second["HM:Vol 20"] == mapping["HM:Vol 20"], "已分配的目录名要沿用，不再改名"


def test_sync_is_incremental_and_idempotent(tmp_path: Path):
    records = [record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)"),
               record("HM:TURNOVER_20", "ts_mean(turn, 20)"),
               record("HM:NEW_ML", "dl_predict(model=GRU)")]
    out = tmp_path / "bundles"

    first = sync(records, out_dir=out, verify=False)
    assert first.actions[ACTION_NEW] == 3
    assert sorted(first.compiled) == ["turnover_20", "vol_20"]
    hashes = bundle_hashes(out / "vol_20")

    second = sync(records, out_dir=out, verify=False)
    assert second.actions == {ACTION_NEW: 0, ACTION_CHANGED: 0, ACTION_UNCHANGED: 3,
                              "REBUILD": 0, ACTION_RETIRED: 0}
    assert second.compiled == [] and bundle_hashes(out / "vol_20") == hashes, "幂等：不重写产物"


def test_expression_change_rebuilds_and_records_history(tmp_path: Path):
    out = tmp_path / "bundles"
    original = record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)")
    sync([original], out_dir=out, verify=False)
    before = bundle_hashes(out / "vol_20")

    changed = record("HM:VOL_20", "ts_std(returns, 20)")
    result = sync([changed], out_dir=out, verify=False)
    assert result.actions[ACTION_CHANGED] == 1 and result.compiled == ["vol_20"]
    assert bundle_hashes(out / "vol_20") != before
    state = load_state(out / "_state.json")
    history = state["factors"]["HM:VOL_20"]["history"]
    assert [entry["event"] for entry in history] == ["new", "changed"]


def test_model_ops_go_to_offline_fields_not_operators(tmp_path):
    """模型/文本类因子按行业口径归到"离线落成字段"，不该占算子需求单。"""
    from factor_ops.target_sync import _write_todos
    rows = [
        {"factor_id": "HM:A", "status": "BLOCKED_OP", "expression": "dl_predict(model=x)",
         "reason": "未登记算子：dl_predict", "industry_category": "模型/文本输出·应离线落成字段",
         "functions": "dl_predict", "library_fields": ""},
        {"factor_id": "HM:B", "status": "BLOCKED_OP", "expression": "ts_whatever(close, 20)",
         "reason": "未登记算子：ts_whatever", "industry_category": "未注册算子",
         "functions": "ts_whatever", "library_fields": "close"},
    ]
    _write_todos(tmp_path, rows, [])
    offline = (tmp_path / "todo" / "offline_fields.md").read_text(encoding="utf-8")
    operators = (tmp_path / "todo" / "operators.md").read_text(encoding="utf-8")
    assert "HM:A" in offline and "HM:A" not in operators
    assert "HM:B" in operators and "HM:B" not in offline
    assert "行业口径" in operators


def test_blocked_items_land_in_todo_files(tmp_path: Path):
    out = tmp_path / "bundles"
    records = [
        record("HM:MODEL_OUT", "dl_predict(model=GRU)"),          # 模型/文本 → 应离线落成字段
        record("HM:MISSING_OP", "ts_whatever(close, 20)"),        # 普通未注册算子 → 注册后可用
        record("HM:UNKNOWN_FIELD", "ts_mean(not_a_registered_field, 20)"),
        record("HM:UNBOUND", "stddev(eps_est)"),
        record("HM:NO_EXPR", ""),
        record("HM:WANT_DATA", "ts_mean(factor_returns, 60)"),
    ]
    result = sync(records, out_dir=out, verify=False)
    assert result.todos["offline_fields"][0]["factor_id"] == "HM:MODEL_OUT", "模型类不该占算子需求单"
    assert result.todos["operators"][0]["factor_id"] == "HM:MISSING_OP"
    assert result.todos["fields"][0]["factor_id"] == "HM:UNKNOWN_FIELD"
    assert {item["factor_id"] for item in result.todos["definitions"]} == {"HM:UNBOUND", "HM:NO_EXPR"}
    assert result.todos["data"][0]["factor_id"] == "HM:WANT_DATA"
    for bucket in ("operators", "fields", "data", "definitions", "offline_fields"):
        text = (out / "todo" / f"{bucket}.md").read_text(encoding="utf-8")
        assert "补齐后重跑" in text


def test_library_side_upgrade_turns_blocked_into_bundle(tmp_path: Path):
    """字典没变、只是库侧条件补齐（算子/数据到位）→ 必须自动落产物。"""
    out = tmp_path / "bundles"
    records = [record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)")]
    sync(records, out_dir=out, verify=False)
    state = load_state(out / "_state.json")
    # 模拟「这条上次被阻断、产物没写」的历史状态
    state["factors"]["HM:VOL_20"]["status"] = "BLOCKED_OP"
    (out / "_state.json").write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    import shutil

    shutil.rmtree(out / "vol_20")

    result = sync(records, out_dir=out, verify=False)
    assert result.actions[ACTION_CHANGED] == 1
    assert result.compiled == ["vol_20"] and (out / "vol_20" / "spec.json").exists()


def test_removed_factor_is_retired_but_kept(tmp_path: Path):
    out = tmp_path / "bundles"
    sync([record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)"),
          record("HM:MOM_12_1", "delay(close, 21) / delay(close, 252) - 1")],
         out_dir=out, verify=False)
    result = sync([record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)")], out_dir=out, verify=False)
    assert result.retired == ["HM:MOM_12_1"]
    assert (out / "mom_12_1" / "factor.py").exists(), "失效因子产物保留，不做静默删除"
    state = load_state(out / "_state.json")
    assert state["factors"]["HM:MOM_12_1"]["status"] == ACTION_RETIRED
    assert "HM:MOM_12_1" in state["slug_index"].values(), "目录名不能被后来者复用"


def test_duplicate_expressions_are_reported_not_merged(tmp_path: Path):
    out = tmp_path / "bundles"
    expression = "ts_std(returns, 20) * sqrt(252)"
    result = sync([record("HM:VOL_20", expression), record("HM:VOL_20_COPY", expression)],
                  out_dir=out, verify=False)
    assert [item["factor_ids"] for item in result.duplicates] == [["HM:VOL_20", "HM:VOL_20_COPY"]]
    assert len(result.compiled) == 2, "两个 ID 各自出目录，是否合并由人决定"
    assert "重复候选" in (out / "todo" / "duplicates.md").read_text(encoding="utf-8")


def test_index_and_report_written(tmp_path: Path):
    out = tmp_path / "bundles"
    result = sync([record("HM:VOL_20", "ts_std(returns, 20) * sqrt(252)")],
                  out_dir=out, verify=False)
    assert Path(result.report_path).exists() and Path(result.state_path).exists()
    index = (out / "submission_index.csv").read_text(encoding="utf-8-sig")
    assert "vol_20" in index and "HM:VOL_20" in index
    report = Path(result.report_path).read_text(encoding="utf-8")
    assert "本次动作" in report and "待办（自动归类）" in report
    state = load_state(out / "_state.json")
    assert state["runs"] and state["updated_at"]
