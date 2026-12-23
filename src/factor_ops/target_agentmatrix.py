"""把本库的标准表达式编译成 AgentMatrix 提交目录（submissions/<name>/ 三文件契约）。

目标端的读取方式取自对方仓库（**只读引用，不改对方任何文件**）：

* ``submissions/README.md``：一个因子一个目录，含 ``factor.py`` / ``spec.json`` / ``test_factor.py``；
* ``scripts/ci_factor_validate.py``：读 ``spec.json`` 的 ``factor_name`` 与 ``required_fields``，
  再用**只含 OHLCV 的合成面板**（60 交易日 × 8 只，seed=42）import ``factor.py`` 的 ``compute(panel)``；
* ``contracts/factor_research.py::FactorResearchSpec``：``spec.json`` 的字段集合。

由此得到三条硬约束，编译器必须自己保证：

1. ``required_fields`` 只能写**面板里真实存在的底层列**（对方的检查是
   ``set(required_fields) <= set(panel.columns)``），派生字段要落到它的底层列上；
2. ``factor.py`` 必须自包含（只依赖 numpy / pandas / math），不得反向 import factor_ops；
3. ``test_factor.py`` 必须能单文件跑（对方 CI 按文件调用 pytest）。

状态只有两类「能生成」：``COMPILED``（在对方 demo 面板上算得出值）与
``COMPILED_DEMO_BLOCKED``（三文件齐备，但依赖 demo 面板没有的字段，提交前需对方补数据或改声明）。
其余 BLOCKED_* 是编译期就被拦下的，必须给出具体原因。
"""

from __future__ import annotations

import ast
import hashlib
import json
from dataclasses import dataclass, field

from . import __version__
from .codegen import RUNTIME, generate, to_python
from .notation import (
    CATEGORY_INCOMPLETE,
    CATEGORY_SOURCE,
    CATEGORY_UNREGISTERED_FIELD,
    CATEGORY_UNREGISTERED_OP,
    classify,
)
from .expr import FUNCTIONS, ExprError, analyze, clean, evaluate, window_argument
from .panel import Context

TARGET_NAME = "agentmatrix-research"
TARGET_CONTRACT = "submissions/{factor.py,spec.json,test_factor.py}"

# 对方 CI 现造的 demo 面板列（照 ci_factor_validate.validate_submission 抄）
DEMO_COLUMNS = ("date", "code", "open", "high", "low", "close", "volume", "amount")
DEMO_SHAPE = {"periods": 60, "codes": 8, "seed": 42, "start": "2021-01-01", "frequency": "B"}

# spec.json 的合法字段（对齐 contracts/factor_research.py::FactorResearchSpec）
SPEC_FIELDS = (
    "factor_name", "library", "version", "display_name", "factor_id", "source_document",
    "formula", "description", "frequency", "sample_scope", "required_fields", "parameters",
    "preprocessing", "neutralization", "validation_targets", "tags", "notes", "metadata",
)
SPEC_REQUIRED = ("factor_name", "library", "version")

# 标准字段 → (面板需提供的底层列, 口径说明)。只影响 required_fields 与备注，不改表达式语义。
FIELD_SOURCES: dict[str, tuple[tuple[str, ...], str]] = {
    "close": (("close",), "复权收盘价；入参需已复权，本文件不改复权基准"),
    "open": (("open",), "复权开盘价；与 close 同一复权基准"),
    "high": (("high",), "复权最高价；与 close 同一复权基准"),
    "low": (("low",), "复权最低价；与 close 同一复权基准"),
    "volume": (("volume",), "成交量（股）；不得用金额代替"),
    "amount": (("amount",), "成交额（元）；面板若只有 total_turnover 由生成代码别名接入"),
    "vwap": (("amount", "volume"), "成交均价 = 成交额 / 成交量"),
    "returns": (("close",), "由同一复权基准收盘价按 code 派生，停牌按缺失"),
    "turn": (("turnover_rate",), "供应商换手率（小数）；面板若只有 turn 列由生成代码别名接入"),
    "index_returns": (("index_returns",), "基准指数收盘价派生，需与个股交易日历一致"),
    "float_shares": (("circulation_a",), "当日已知流通股数"),
    "cap": (("cap",), "总市值（未复权价 × 总股本）"),
}

STATUS_COMPILED = "COMPILED"
STATUS_DEMO_BLOCKED = "COMPILED_DEMO_BLOCKED"
BLOCKED_EMPTY = "BLOCKED_EMPTY"
BLOCKED_SYNTAX = "BLOCKED_SYNTAX"
BLOCKED_MODEL = "BLOCKED_MODEL"
BLOCKED_PROSE = "BLOCKED_PROSE"   # 原文是方法描述/自然语言，不是可执行公式  # 记法/建模问题，不是缺算子也不是语法错
BLOCKED_OP = "BLOCKED_OP"
BLOCKED_FIELD = "BLOCKED_FIELD"
BLOCKED_WINDOW = "BLOCKED_WINDOW"
BLOCKED_DATA = "BLOCKED_DATA"


# --------------------------------------------------------------------------- 确定性校验面板
# 同一份源码同时用于「编译期算黄金值」和「生成的测试文件」——保证两边用的是同一块面板。
PANEL_SOURCE = '''def _panel(periods: int = 900):
    """确定性合成面板（无随机数）：四只股票、价格路径互相交叉、量能相位不同。

    截面排名类因子（correlation(rank(x), rank(y)) 一类）需要排名随时间变化才有有效点，
    所以这里不是两条平行正弦，而是不同周期与相位的叠加；只用于契约与数值核对，
    不用于任何有效性判断。
    """
    dates = pd.bdate_range("2022-01-03", periods=periods)
    frames = []
    for position, code in enumerate(("000001.XSHE", "600000.XSHG", "000002.XSHE", "600004.XSHG")):
        index = np.arange(periods, dtype=float)
        # 价格水平接近、路径互相交叉：截面排名才会随时间变化，
        # 否则 correlation(rank(x), rank(y), d) 一类因子恒为缺失（同一只股票窗内无变化）
        close = 10.0 * (
            1.0 + 0.0012 * index
            + 0.06 * np.sin(index / 9.0 + position)
            + 0.05 * np.sin(index / 23.0 + 1.7 * position)
        )
        open_ = close * (1.0 + 0.004 * np.cos(index / 5.0 + position))
        frames.append(pd.DataFrame({
            "date": dates,
            "code": code,
            "open": open_,
            "high": np.maximum(close, open_) * 1.01,
            "low": np.minimum(close, open_) * 0.99,
            "close": close,
            # 量能也做成交叉的多周期叠加：否则 rank(volume) 在同一只股票窗内几乎不变，
            # correlation(rank(x), rank(y), d) 会整段缺失
            "volume": 1.0e6 * (1.0 + 0.35 * np.sin(index / 4.0 + 2.1 * position)
                               + 0.25 * np.cos(index / 11.0 + 3.3 * position)),
            "amount": 1.0e7 * (1.0 + 0.30 * np.sin(index / 5.0 + 0.9 * position)
                               + 0.20 * np.cos(index / 13.0 + 2.7 * position)),
            "turnover_rate": 0.012 + 0.004 * np.sin(index / 4.0 + position)
                             + 0.002 * np.cos(index / 9.0 + 1.3 * position),
            "index_returns": 0.0004 + 0.008 * np.cos(index / 17.0 + position),
        }))
    return pd.concat(frames, ignore_index=True)


def _reference_frame():
    """面板 + 派生字段：供参照实现（引擎）按与生成代码相同的口径取值。"""
    frame = _panel()
    ordered = frame.sort_values(["code", "date"], kind="mergesort")
    frame["returns"] = ordered.groupby("code", sort=False)["close"].pct_change().reindex(frame.index)
    frame["turn"] = frame["turnover_rate"]
    frame["vwap"] = frame["amount"] / frame["volume"].replace(0, np.nan)
    return frame
'''


def _fixture(columns):
    # Unit-test operands only. Never attached to runtime, CI demo or research data.
    if not columns:
        return PANEL_SOURCE
    return PANEL_SOURCE + f"""
_base_panel = _panel
def _panel(periods=900):
    data = _base_panel(periods)
    for i, field in enumerate({columns!r}, 1):
        if field == 'industry':
            data[field] = data['code'].map({{'000001.XSHE':'A','000002.XSHE':'A','600000.XSHG':'B','600004.XSHG':'B'}})
        elif field in ('peer_cash_profit_25','eps_est'):
            data[field] = [list(range(j%4+1, j%4+26)) for j in range(len(data))]
        elif field=='factor_returns':
            codes = data["code"].nunique()
            data[field] = [[np.cos(j/5), np.sin(j/7)] for j in range(periods)]*codes
        elif field.startswith('dividend_events_y'):
            data[field] = (np.arange(len(data))+i)%3
        elif field not in data:
            x = np.arange(len(data), dtype=float)
            data[field] = i + 2 + np.sin(x/(i+1)) + x*0.001
    if "float_shares" in data:
        data["circulation_a"] = data.pop("float_shares")
    return data
"""


def _namespace(columns=()) -> dict:
    """执行 PANEL_SOURCE，拿到与生成测试完全相同的面板构造器。"""
    import numpy as np  # noqa: F401  面板源码在命名空间里用到
    import pandas as pd  # noqa: F401

    scope: dict = {"pd": pd, "np": np}
    exec(compile(_fixture(columns), "<panel_source>", "exec"), scope)  # noqa: S102
    return scope


def _goldens(expression: str, columns=()) -> list[tuple[str, str, float]]:
    """用参照引擎在确定性面板上取黄金值：每只股票的首个与末个有效点。"""
    scope = _namespace(columns)
    frame = scope["_reference_frame"]()
    if "circulation_a" in frame:
        frame["float_shares"] = frame["circulation_a"]
    values = evaluate(expression, Context(frame))
    rows: list[tuple[str, str, float]] = []
    working = frame.assign(_value=values.reindex(frame.index))
    for code, part in working.dropna(subset=["_value"]).groupby("code", sort=True):
        picks = [part.iloc[0]]
        if len(part) > 1:
            picks.append(part.iloc[-1])
        for row in picks:
            rows.append((str(code), str(row["date"].date()), float(row["_value"])))
    return rows


# --------------------------------------------------------------------------- 命名与字段解析
def slug_for(factor_id: str) -> str:
    """把本库主键（HM:VOL_20）变成对方习惯的 snake_case 目录名（vol_20）。"""
    import hashlib as _hashlib

    text = factor_id.split(":", 1)[-1].strip().lower()
    # 目录名只保留 ASCII：中文名在对方 CI 里会变成列名与路径，跨平台容易出事
    cleaned = "".join(char if (char.isalnum() and char.isascii()) else "_" for char in text)
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    slug = cleaned.strip("_")
    if not slug:
        slug = "factor_" + _hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]
    if slug[0].isdigit():
        slug = "factor_" + slug
    return slug[:48].strip("_") or "factor"


def panel_fields(fields: list[str], groups: list[str]) -> tuple[list[str], list[str], list[str]]:
    """标准字段 → 底层面板列；返回（required_fields, 派生说明, 无法映射的字段）。"""
    required: list[str] = []
    notes: list[str] = []
    unresolved: list[str] = []
    for name in [*fields, *groups]:
        if name in FIELD_SOURCES:
            columns, note = FIELD_SOURCES[name]
            for column in columns:
                if column not in required:
                    required.append(column)
            notes.append(f"{name} ← {' + '.join(columns)}：{note}")
        elif name == "industry":
            unresolved.append(name)
        else:
            unresolved.append(name)
            required.append(name)
    return required, notes, unresolved


def _windows(expression: str) -> list[int]:
    tree = ast.parse(clean(expression), mode="eval")
    found: list[int] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        position = window_argument(getattr(node.func, "id", "") or "")
        if position < 0 or len(node.args) <= position:
            continue
        argument = node.args[position]
        if isinstance(argument, ast.Constant) and isinstance(argument.value, int):
            found.append(int(argument.value))
    return sorted(set(found))


def window_placeholders(expression: str) -> list[tuple[str, str]]:
    """窗口参数写成了名字（如 ``stddev(surprise, n)`` 的 ``n``）——那是占位符，不是字段。

    行业口径：窗口必须写成显式数值（Qlib / WorldQuant BRAIN 都不接受隐含窗口），
    所以这类要归到「定义不全」，而不是「未注册字段」——避免把"原文没写窗口"说成"字段名写错"。
    """
    problems: list[tuple[str, str]] = []
    try:
        tree = ast.parse(clean(expression), mode="eval")
    except SyntaxError:
        return problems
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = getattr(node.func, "id", "") or ""
        index = window_argument(name) if name in FUNCTIONS else -1
        if index < 0 or index >= len(node.args):
            continue
        argument = node.args[index]
        if isinstance(argument, ast.Name):
            problems.append((argument.id, f"{name}(..., {argument.id}) 的窗口写成了名字 {argument.id}"))
    return problems


def _missing_window_arguments(expression: str) -> list[str]:
    """滚动算子少给窗口、或窗口不是常量时，报出具体调用，而不是抛 Python 异常。

    ``stddev(eps_est)`` 这类写法在字典里真实存在（原文只写了 n），必须给出可读原因。
    """
    problems: list[str] = []
    tree = ast.parse(clean(expression), mode="eval")
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = getattr(node.func, "id", "") or ""
        if node.keywords:
            # 例：delay(x, report=1) —— 表达式语言只接位置参数，关键字写法要回原文确认
            keyword = node.keywords[0].arg
            problems.append(f"{name}() 用了不支持的参数 {keyword}=（写法待回原文确认）")
            continue
        position = window_argument(name)
        if position < 0:
            continue
        if len(node.args) <= position:
            problems.append(f"{name}() 少第 {position + 1} 个参数（窗口）")
        elif not isinstance(node.args[position], ast.Constant):
            problems.append(f"{name}() 的窗口不是常量")
    return sorted(set(problems))


# --------------------------------------------------------------------------- 编译产物
@dataclass
class CompileResult:
    factor_id: str
    slug: str
    status: str
    reason: str
    expression: str
    functions: list[str] = field(default_factory=list)
    fields: list[str] = field(default_factory=list)
    required_fields: list[str] = field(default_factory=list)
    demo_ready: bool = False
    files: dict[str, str] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    missing_ops: list[str] = field(default_factory=list)
    industry_category: str = ""   # 行业口径类别（不自己贴性质判断，见 factor_ops.notation）
    standard_form: str = ""       # 行业标准写法 / 应做什么
    industry_source: str = ""     # 该口径来自哪家平台

    @property
    def compiled(self) -> bool:
        return self.status in (STATUS_COMPILED, STATUS_DEMO_BLOCKED)

    def manifest(self) -> dict:
        return {
            "factor_id": self.factor_id,
            "factor_name": self.slug,
            "target": TARGET_NAME,
            "target_contract": TARGET_CONTRACT,
            "status": self.status,
            "reason": self.reason,
            "expression": self.expression,
            "expression_sha256": hashlib.sha256(self.expression.encode("utf-8")).hexdigest(),
            "functions": self.functions,
            "library_fields": self.fields,
            "required_fields": self.required_fields,
            "demo_ready": self.demo_ready,
            "notes": self.notes,
            "generator": f"factor-ops {__version__}",
            "files": {name: hashlib.sha256(text.encode("utf-8")).hexdigest()
                      for name, text in self.files.items()},
        }


def _factor_py(record: dict, result_expression: str, display: str) -> str:
    doc = [
        f'"""{display or "因子"}（{slug_for(record.get("factor_id", ""))}）',
        "",
        f"执行表达式：{result_expression}",
        "",
        "本文件由 factor-ops 编译器生成，测试参考由独立表达式入口生成，",
        "只依赖 numpy / pandas / math，可直接被目标仓库的 submissions CI import 执行。口径：",
        "  * 按 code 分组、按 date 升序，禁止跨股票混窗；",
        "  * 滚动统计按完整窗口计算；计数只统计非空值；",
        "  * 输出与输入面板索引严格对齐（不改行序、不改长度）。",
        '"""',
    ]
    return repr("\n".join(doc)[3:-3]) + "\n" + RUNTIME + "\n\n" + to_python(clean(result_expression)) + "\n"


def _spec(record: dict, slug: str, fields: list[str], groups: list[str],
          required: list[str], notes: list[str], expression: str) -> dict:
    windows = _windows(expression)
    functions = analyze(expression).functions
    parameters: dict = {}
    if windows:
        parameters["windows"] = windows
        parameters["min_periods"] = "full_window"
    if "stddev" in functions or "ts_std" in functions or "resid_std" in functions:
        parameters["ddof"] = 0
    if groups:
        parameters["group_by"] = groups[0]
    elif functions:
        parameters["group_by"] = "code"
    tags = [tag for tag in (record.get("category", ""), record.get("subcategory", "")) if tag]
    tags += [f"op:{name}" for name in functions[:4]]
    formula = (record.get("formula_expr") or "").strip() or expression
    return {
        "factor_name": slug,
        "library": "custom",
        "version": "1.0.0",
        "display_name": record.get("name_cn") or slug,
        "factor_id": record.get("factor_id", ""),
        "source_document": (record.get("link_original") or record.get("data_source") or "").strip(),
        "formula": formula,
        "description": (record.get("definition") or "").strip()[:400],
        "frequency": "day",
        "sample_scope": (record.get("coverage") or "").strip(),
        "required_fields": required,
        "parameters": parameters,
        "preprocessing": ["复权收盘价（入参需已复权）", "停牌按缺失处理", "滚动窗口不足不填充"],
        "neutralization": [],
        "tags": tags,
        "notes": [f"计算表达式：{expression}", *notes,
                  f"代码由 factor-ops {__version__} 编译生成，未改动目标仓库任何文件"],
        "metadata": {
            "origin_factor_id": record.get("factor_id", ""),
            "calc_expr": expression,
            "generator": f"factor-ops {__version__}",
            "target": TARGET_NAME,
            "windows": windows,
            "functions": functions,
            "source_fields": [*fields, *groups],
        },
    }


TEST_HEADER = '''"""{display}（{name}）提交测试。

由 factor-ops 编译器生成，供目标仓库按文件单独运行（其 CI 就是这么调 pytest 的）。
覆盖：索引对齐、输入乱序、预热缺失、空面板、缺列报错、黄金值（参照引擎在确定性
面板上算出的首末有效点，容差 1e-9 相对量级）。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factor import compute


'''

TEST_BODY = '''

GOLDENS = {goldens}

NONNULL_EXPECTED = {nonnull}


class Test{cls}(unittest.TestCase):
    def test_index_alignment(self):
        panel = _panel()
        result = compute(panel)
        self.assertEqual(len(result), len(panel))
        self.assertTrue(result.index.equals(panel.index))

    def test_shuffled_input_gives_same_values(self):
        panel = _panel()
        shuffled = panel.sample(frac=1.0, random_state=11)
        straight = compute(panel)
        mixed = compute(shuffled)
        self.assertEqual(list(mixed.index), list(shuffled.index))
        np.testing.assert_allclose(
            mixed.sort_index().to_numpy(), straight.sort_index().to_numpy(),
            rtol=1e-12, atol=1e-15, equal_nan=True,
        )

    def test_warmup_is_missing(self):
        result = compute(_panel(periods=5))
        self.assertTrue(result.isna().any(), "短面板应产生缺失，不许用更短窗口凑值")

    def test_empty_panel(self):
        self.assertEqual(len(compute(_panel(periods=1).iloc[0:0])), 0)

    def test_missing_field_raises(self):
        panel = _panel(periods=5).drop(columns=["{drop_field}"])
        with self.assertRaises((KeyError, ValueError)):
            compute(panel)

    def test_no_infinities(self):
        result = compute(_panel())
        self.assertFalse(np.isinf(result.to_numpy()).any(), "分母保护失效会产生 inf")

    def test_golden_values(self):
        panel = _panel()
        result = compute(panel)
        lookup = {}
        for date, code, value in zip(panel["date"], panel["code"], result.to_numpy()):
            if pd.notna(value):
                lookup[(code, str(pd.Timestamp(date).date()))] = float(value)
        for code, date, expected in GOLDENS:
            with self.subTest(code=code, date=date):
                self.assertIn((code, date), lookup)
                self.assertLessEqual(
                    abs(lookup[(code, date)] - expected),
                    1e-9 * max(1.0, abs(expected)),
                )
        self.assertGreaterEqual(len(lookup), NONNULL_EXPECTED)


if __name__ == "__main__":
    unittest.main()
'''


def _test_file(record: dict, slug: str, expression: str, columns=()) -> str:
    scope = _namespace(columns)
    frame = scope["_reference_frame"]()
    if "circulation_a" in frame:
        frame["float_shares"] = frame["circulation_a"]
    values = evaluate(expression, Context(frame))
    if not values.dropna().map(lambda x: -float("inf") < x < float("inf")).all():
        raise ExprError("E_DEGENERATE", "测试结果含无穷值")
    nonnull = int(values.notna().sum())
    goldens = _goldens(expression,columns)
    if not goldens:
        raise ExprError("E_DEGENERATE", "测试输入无有效点，需核对预热长度或计算定义")
    generated = generate(expression)
    drop_map = {"returns": "close", "vwap": "amount", "turn": "turnover_rate", "amount": "amount", "float_shares":"circulation_a"}
    drop_field = drop_map.get(generated.fields[0], generated.fields[0]) if generated.fields else "close"
    cls = "".join(part.capitalize() for part in slug.split("_")) or "Factor"
    header = TEST_HEADER.replace("{display}", slug).replace("{name}", slug)
    body = (TEST_BODY.replace("{cls}", cls).replace("{goldens}", repr(goldens))
            .replace("{nonnull}", str(nonnull)).replace("{drop_field}", drop_field))
    if not evaluate(expression,Context(frame.groupby("code").head(5))).isna().any():
        body = body.replace('self.assertTrue(result.isna().any(), "短面板应产生缺失，不许用更短窗口凑值")','self.assertTrue(result.notna().all(), "无预热的测试表达式应直接有值")')
    return header + _fixture(columns) + body


def _compile_record(record: dict, *, library_version: str = "1.0.0") -> CompileResult:
    """把字典里的一行编译成提交三文件；不确定的一律停下并给出原因。"""
    factor_id = str(record.get("factor_id") or "").strip()
    slug = slug_for(factor_id)
    expression = clean(str(record.get("calc_expr") or ""))
    if not expression:
        return CompileResult(factor_id, slug, BLOCKED_EMPTY, "字典未提供计算表达式", expression)

    info = analyze(expression)
    if info.error:
        status = BLOCKED_SYNTAX
        if info.error.startswith("E_EMPTY"):
            status = BLOCKED_EMPTY
        verdict = classify(expression, info.unknown_functions)
        return CompileResult(factor_id, slug, status, info.error, expression,
                             functions=info.functions, fields=info.fields,
                             industry_category=verdict.category, standard_form=verdict.standard_form,
                             industry_source=verdict.source)
    if info.unknown_functions:
        verdict = classify(expression, info.unknown_functions)
        return CompileResult(factor_id, slug, BLOCKED_OP,
                             "未登记算子：" + ", ".join(info.unknown_functions), expression,
                             functions=info.functions, fields=info.fields,
                             industry_category=verdict.category, standard_form=verdict.standard_form,
                             industry_source=verdict.source)
    placeholders = window_placeholders(expression)
    if placeholders:
        names = {item[0] for item in placeholders}
        info.unknown_fields = [item for item in info.unknown_fields if item not in names]
        detail = "；".join(item[1] for item in placeholders)
        return CompileResult(factor_id, slug, BLOCKED_WINDOW,
                             f"窗口写成占位符：{detail}（回原文定窗口，不猜）", expression,
                             functions=info.functions, fields=info.fields,
                             industry_category=CATEGORY_INCOMPLETE,
                             standard_form="把窗口写成显式数值（例：`stddev(surprise, 8)`）；"
                                           "Qlib / BRAIN 同样不接受隐含窗口",
                             industry_source=CATEGORY_SOURCE[CATEGORY_INCOMPLETE])
    if info.unknown_fields:
        return CompileResult(factor_id, slug, BLOCKED_FIELD,
                             "未登记字段：" + ", ".join(info.unknown_fields), expression,
                             functions=info.functions, fields=info.fields,
                             industry_category=CATEGORY_UNREGISTERED_FIELD,
                             standard_form="解法是提供该字段的数据（或按行业做法显式声明字段别名），不是改公式；"
                                           "Qlib 同样只认已登记的字段（`$field` / 点时 `$$field`）",
                             industry_source=CATEGORY_SOURCE[CATEGORY_UNREGISTERED_FIELD])
    unbound = _missing_window_arguments(expression)
    if unbound:
        return CompileResult(factor_id, slug, BLOCKED_WINDOW,
                             "窗口/参数待确认：" + "；".join(unbound) + "（回原文确认，不猜）",
                             expression, functions=info.functions, fields=info.fields,
                             industry_category=CATEGORY_INCOMPLETE,
                             standard_form="把窗口/参数写成显式数值后即可表达；Qlib / BRAIN 同样不接受隐含窗口",
                             industry_source=CATEGORY_SOURCE[CATEGORY_INCOMPLETE])
    try:
        generated = generate(expression)
    except Exception as error:  # noqa: BLE001  生成期错误按语法/参数分别归因
        code = getattr(error, "code", "")
        if code == "E_SYNTAX":
            verdict = classify(expression, info.unknown_functions)
            return CompileResult(factor_id, slug, BLOCKED_SYNTAX, f"非单因子表达式：{error}", expression,
                                 functions=info.functions, fields=info.fields,
                                 industry_category=verdict.category, standard_form=verdict.standard_form,
                                 industry_source=verdict.source)
        return CompileResult(factor_id, slug, BLOCKED_WINDOW,
                             "参数不合法：位置参数（窗口/滞后天数）缺失或写法与签名不符，回原文确认"
                             f"（底层报错 {type(error).__name__}）", expression,
                             functions=info.functions, fields=info.fields)

    required, note_lines, unresolved = panel_fields(generated.fields, generated.groups)
    # Registered inputs are required at runtime, not at compile time.
    from .fields import FIELD_CONTRACT
    if ('factor_returns' in unresolved and 'multi_resid' not in info.functions) or 'dividend' in unresolved or ('eps_est' in unresolved and 'vector_mean' not in info.functions and 'vector_std' not in info.functions):
        return CompileResult(factor_id, slug, BLOCKED_DATA,
                             "字段无面板来源：" + ", ".join(unresolved), expression,
                             functions=info.functions, fields=info.fields,
                             required_fields=required)

    for key in ('cap','float_shares'):
        if key in generated.fields:
            unresolved.append(key)
    for key in unresolved:
        if key not in required and key not in FIELD_SOURCES:
            required.append(key)
        contract = FIELD_CONTRACT[key]
        note_lines.append(f"{key}：{contract['basis']}；禁止：{contract['blocked_if']}")
    if unresolved:
        note_lines.append('外部列须按 date、code 提供当时可见的值；单元测试仅用数学测试输入，不代表真实数据。')
    missing_demo = [name for name in required if name not in DEMO_COLUMNS]
    demo_ready = not missing_demo
    status = STATUS_COMPILED if demo_ready else STATUS_DEMO_BLOCKED
    reason = "可在目标 demo 面板（OHLCV）上执行" if demo_ready else (
        "目标 demo 面板缺字段：" + ", ".join(missing_demo) + "（提交前需对方补数据或改声明）")

    try:
        files = {
            "factor.py": _factor_py(record, expression, str(record.get("name_cn") or slug)),
            "spec.json": json.dumps(
                _spec(record, slug, generated.fields, generated.groups, required, note_lines, expression),
                ensure_ascii=False, indent=2) + "\n",
            "test_factor.py": _test_file(record, slug, expression, unresolved),
        }
    except ExprError as error:
        # 参照面板拿不到字段 → 连黄金值都算不出来，不许生成无法自证的提交
        return CompileResult(factor_id, slug, BLOCKED_DATA,
                             "未能生成测试参考值：" + error.message, expression,
                             functions=info.functions, fields=info.fields,
                             required_fields=required)
    notes = [*note_lines, f"目标契约：{TARGET_CONTRACT}",
             f"对方 demo 面板列：{', '.join(DEMO_COLUMNS)}"]
    return CompileResult(factor_id, slug, status, reason, expression, info.functions,
                         info.fields, required, demo_ready, files, notes)

def compile_record(record: dict, *, library_version: str = "1.0.0") -> CompileResult:
    from .lowering import lower
    original = clean(str(record.get('calc_expr') or ''))
    fid = str(record.get('factor_id') or '').strip()
    from .library_input import looks_like_prose, to_canonical
    # calc_expr 为空时真正要看的是 formula_expr；先转写，再判断是不是整句方法描述
    effective = original or clean(str(record.get('formula_expr') or ''))
    if effective and looks_like_prose(to_canonical(effective)[0]):
        return CompileResult(fid, slug_for(fid), BLOCKED_PROSE,
                             "原文是方法描述，不是可执行公式：" + effective[:60]
                             + "（需要研究侧给出写法或落成字段）", original)
    if "~" in original:
        # 统计记法（y ~ 一组特征）没有写明具体因子，无法从公式反推回归输入，必须回原文确认
        return CompileResult(fid, slug_for(fid), BLOCKED_MODEL,
                             "回归记法待显式化：请列出被解释变量与各解释变量字段（单变量用 ols_resid/Resi(y, x, d)，"
                             "多变量用 multi_resid(y, factor_returns, d)），或用已算好的残差字段",
                             original)
    try:
        text, missing = lower(record)
        result = _compile_record(dict(record,calc_expr=text),library_version=library_version)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, RecursionError, SyntaxError, OverflowError) as exc:
        return CompileResult(fid,slug_for(fid),BLOCKED_WINDOW,str(exc),original)
    result.missing_ops = missing
    if result.compiled:
        spec = json.loads(result.files['spec.json'])
        spec['metadata']['original_expr'] = record.get('calc_expr')
        if 'vector_std' in result.functions:
            spec['parameters']['ddof'] = 0
            spec['notes'].append('eps_est：公司、预测期和快照时点一致的分析师数值向量；总体标准差。')
        if 'multi_resid' in result.functions:
            spec['notes'].append('factor_returns：按日期提供等维、固定顺序的多因子收益向量；含截距，先取每窗末端残差，再依公式计算。')
        spec['metadata']['operator_defs'] = record.get('operator_defs') or {}
        result.files['spec.json'] = json.dumps(spec,ensure_ascii=False,indent=2)+'\n'
    return result
