"""面板契约与对齐工具。

约定（可执行版，见 docs/field_contract.md）：
  * 主键 (date, code) 唯一；重复即报 E_DUPLICATE_KEY。
  * 计算前按 (code, date) 稳定升序，算完按输入索引还原顺序。
  * 字段缺失即报 E_MISSING_FIELD，不用近似值顶替。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

KEY_COLUMNS = ("date", "code")


class ContractError(ValueError):
    """数据契约不满足：缺字段、重复主键、非法参数。"""


def require(panel: pd.DataFrame, columns) -> None:
    missing = [c for c in columns if c not in panel.columns]
    if missing:
        raise ContractError("E_MISSING_FIELD: 缺少字段 " + str(missing))


def validate_keys(panel: pd.DataFrame) -> None:
    require(panel, KEY_COLUMNS)
    duplicated = int(panel.duplicated(subset=list(KEY_COLUMNS)).sum())
    if duplicated:
        raise ContractError("E_DUPLICATE_KEY: (date, code) 重复 " + str(duplicated) + " 行")


def frame(panel: pd.DataFrame, columns=()) -> pd.DataFrame:
    """取出主键与数值列，规范化类型，按 (code, date) 稳定升序。"""
    columns = list(columns)
    require(panel, (*KEY_COLUMNS, *columns))
    work = panel.loc[:, [*KEY_COLUMNS, *columns]].copy()
    work["date"] = pd.to_datetime(work["date"]).dt.normalize()
    work["code"] = work["code"].astype(str)
    for column in columns:
        work[column] = pd.to_numeric(work[column], errors="coerce")
    return work.sort_values(list(KEY_COLUMNS)[::-1], kind="mergesort")


def align(values: pd.Series, panel: pd.DataFrame) -> pd.Series:
    """把按 (code, date) 排序算出的结果还原到输入面板的行序。"""
    named = pd.Series(values.to_numpy(dtype="float64"), index=values.index, name=values.name)
    return named.reindex(panel.index).astype("float64")


class Context:
    """一次计算的上下文：持有已校验面板，并提供字段取值。"""

    def __init__(self, panel: pd.DataFrame, fields: dict | None = None):
        validate_keys(panel)
        self.panel = panel
        self.codes = panel["code"].astype(str)
        self._fields = dict(fields or {})

    def series(self, name: str) -> pd.Series:
        if name in self._fields:
            values = self._fields[name].reindex(self.panel.index)
            return pd.to_numeric(values, errors="coerce").astype("float64")
        require(self.panel, [name])
        return pd.to_numeric(self.panel[name], errors="coerce").astype("float64")

    def raw(self, name: str) -> pd.Series:
        """原样取列（分类字段如 industry 不能转数值）。"""
        if name in self._fields:
            return self._fields[name].reindex(self.panel.index)
        require(self.panel, [name])
        return self.panel[name]

    def sorted_frame(self, columns=()) -> pd.DataFrame:
        return frame(self.panel, columns)

    def with_field(self, name: str, values: pd.Series) -> "Context":
        derived = dict(self._fields)
        aligned = values.reindex(self.panel.index)
        if pd.api.types.is_numeric_dtype(aligned):
            aligned = aligned.astype("float64")
        derived[name] = aligned
        return Context(self.panel, derived)
