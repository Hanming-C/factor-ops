"""把本库的规范表达式降到目标验证器（AgentMatrix）自己的公式词汇上。

与 ``target_agentmatrix`` 的区别：那里生成自包含的 Python 实现，能算但与目标
算子库无关；这里生成的是**目标编译器能解析、目标算子库能执行**的公式，因此
"验证器看得懂"是实测结论，而不是格式声明。

三类结果：

* ``NATIVE_OK``：降级后的公式在目标 ``compile_formula`` 里解析成功。
* ``BLOCKED_UPSTREAM_OP``：用到目标算子库没有的算子（缺口清单的来源）。
* ``BLOCKED_UPSTREAM_PARSE``：降级后目标解析器仍不认，属于编译器缺陷，必须修。
"""
from __future__ import annotations

import ast
import json
import math
from dataclasses import dataclass, field

from . import __version__
from . import upstream
from .expr import ALIASES, analyze, clean, known
from .lowering import lower
from .target_agentmatrix import slug_for

TARGET_NAME = "agentmatrix-native"

#: 本库算子 → 目标公式词汇。目标端只有这些名字能落到它自己的算子库实现上。
NATIVE_OPS: dict[str, str] = {
    "abs": "ABS",
    "log": "LOG",
    "sign": "SIGN",
    "rank": "RANK",
    "ts_rank": "TS_RANK",
    "ts_mean": "MEAN",
    "stddev": "STD",
    "ts_std": "STD",
    "ts_sum": "SUM",
    "ts_max": "MAX",
    "ts_min": "MIN",
    "delta": "DELTA",
    "ts_delta": "DELTA",
    "correlation": "CORR",
    "ts_corr": "CORR",
    "ols_slope": "REGBETA",
    "covariance": "COV",
    "scale": "SCALE",
    "decay_linear": "DECAY_LINEAR",
}

#: 目标端**现有词汇之外**的算子：我们算子 → (目标名, 形态)。
#: 只有该名字在上游探测通过（真的编译并算过一次）时才会被使用，否则按缺口上报。
NATIVE_EXT_OPS: dict[str, tuple[str, str]] = {
    "zscore": ("ZSCORE", "panel1"),
    "winsorize": ("WINSORIZE", "panel1"),
    "ts_median": ("TS_MEDIAN", "windowed"),
    "ts_count": ("TS_COUNT", "windowed"),
    "ts_product": ("TS_PRODUCT", "windowed"),
    "count": ("TS_COUNT", "windowed"),
    "vector_std": ("VECTOR_STD", "panel1"),
    "vector_mean": ("VECTOR_MEAN", "panel1"),
    "peer_median25": ("VECMEDIAN25", "panel1"),
    "max": ("MAX2", "elem2"),
    "min": ("MIN2", "elem2"),
    "industry_mean": ("GROUP_MEAN", "group"),
    "industry_median": ("GROUP_MEDIAN", "group"),
    "group_rank": ("GROUP_RANK", "group"),
    "neutralize": ("INDNEUTRALIZE", "group"),
    "ols_resid": ("REGRESID", "reg2"),
    "resid_std": ("RESIDUAL_STD", "reg2"),
    "multi_resid": ("MULTIRESID", "reg2"),
}

#: 需要 (x, d) 两个参数、且目标端按窗口透传的算子。
NATIVE_WINDOWED = {"MEAN", "STD", "SUM", "MAX", "MIN", "TS_RANK", "DELTA", "DECAY_LINEAR"}

#: 字段名 → 目标公式里的写法（目标端按 name.upper()，再回落 name.lower()）。
NATIVE_FIELDS = {
    "close": "CLOSE", "open": "OPEN", "high": "HIGH", "low": "LOW",
    "volume": "VOLUME", "amount": "AMOUNT", "vwap": "VWAP",
    "returns": "RETURNS", "turnover_rate": "TURNOVER_RATE", "turn": "TURNOVER_RATE",
    "float_shares": "FLOAT_SHARES", "index_returns": "INDEX_RETURNS",
}

#: 目标端由其他列现算的字段：面板需要提供的底层列不是它自己。
NATIVE_DERIVED = {"vwap": ["amount", "volume"]}

STATUS_OK = "NATIVE_OK"
STATUS_OP = "BLOCKED_UPSTREAM_OP"
STATUS_PARSE = "BLOCKED_UPSTREAM_PARSE"
STATUS_FIELDS = "BLOCKED_FIELDS"
STATUS_WINDOW = "BLOCKED_WINDOW"
STATUS_MODEL = "BLOCKED_MODEL"

#: 不是算子问题的名字：训练/推理、符号回归、映射等，补算子库也解决不了，单独归类。
MODEL_OPS = frozenset({
    "dl_predict", "sde_vol", "expected_component", "fama_macbeth", "map_to_equity",
    "symbolic_regression", "pca", "resid",
})
STATUS_SYNTAX = "BLOCKED_SYNTAX"
STATUS_EMPTY = "BLOCKED_EMPTY"


class NativeError(ValueError):
    """降级失败；``status`` 说明是缺口、语法还是编译器缺陷。"""

    def __init__(self, status: str, message: str, missing: list[str] | None = None):
        super().__init__(message)
        self.status = status
        self.missing = missing or []


@dataclass
class NativeLowering:
    status: str
    formula: str | None = None
    expression: str = ""
    notes: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    reason: str = ""

    @property
    def ok(self) -> bool:
        return self.status == STATUS_OK


def _num(node: ast.AST) -> str:
    if not isinstance(node, ast.Constant) or isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
        raise NativeError(STATUS_WINDOW, f"窗口/次幂参数未绑定到具体数值：{ast.unparse(node)}")
    value = float(node.value)
    if value.is_integer():
        return str(int(value))
    return repr(value)


def extension_available(name: str) -> bool:
    """上游探测（真的编译 + 算一次）通过才认为这个扩展算子可用。

    目标本来就有的名字（如 INDNEUTRALIZE）按基础词汇算，不需要补丁。
    """
    try:
        capabilities = upstream.capabilities()
    except upstream.UpstreamNotAvailable:
        return False
    return name in capabilities["base"] or bool(capabilities["extension"].get(name))


def requires_patch(formula: str) -> list[str]:
    """公式里用到哪些「目标还没有、需要补丁」的算子（按名字在公式里出现判断）。"""
    if not formula:
        return []
    try:
        extension = upstream.capabilities()["extension"]
    except upstream.UpstreamNotAvailable:
        return []
    return sorted(name for name in upstream.EXTENSION_PROBES
                  if extension.get(name) and name in formula)


def group_field(node: ast.AST) -> str:
    """组内算子的第二个参数必须是裸字段名（目标端只接受列名，不接受表达式）。"""
    if isinstance(node, ast.Name) and known(node.id):
        return node.id.upper()
    raise NativeError(STATUS_SYNTAX, "组内算子的分组参数必须是已登记字段名，如 industry")


class _Lower:
    def __init__(self) -> None:
        self.missing: list[str] = []
        self.notes: list[str] = []

    def emit(self, node: ast.AST) -> str:
        if isinstance(node, ast.Expression):
            return self.emit(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise NativeError(STATUS_SYNTAX, "只允许数值常量")
            return _num(node)
        if isinstance(node, ast.Name):
            # 已登记字段一律按目标的“大写名 → 同名列”规则落地；目标端能不能拿到
            # 这一列由它的字段覆盖检查决定，不由我们替它判断。
            if node.id in NATIVE_FIELDS:
                return NATIVE_FIELDS[node.id]
            if known(node.id):
                return node.id.upper()
            raise NativeError(STATUS_FIELDS, f"字段未登记：{node.id}", [node.id])
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return f"(-{self.emit(node.operand)})"
        if isinstance(node, ast.BinOp):
            left, right = self.emit(node.left), self.emit(node.right)
            if isinstance(node.op, ast.Pow):
                return f"({left} ^ {right})"
            symbol = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}.get(type(node.op))
            if symbol is None:
                raise NativeError(STATUS_SYNTAX, "不支持的运算符 " + type(node.op).__name__)
            return f"({left} {symbol} {right})"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            return self._call(node.func.id, node.args)
        raise NativeError(STATUS_SYNTAX, "不支持的语法节点 " + type(node).__name__)

    def _call(self, name: str, args: list[ast.AST]) -> str:
        name = ALIASES.get(name, name)   # 平台别名（rolling_ols_beta 等）先归一到规范名
        if name in ("delay", "ts_delay"):
            if len(args) != 2:
                raise NativeError(STATUS_SYNTAX, f"{name} 需要 (x, d)")
            inner = self.emit(args[0])
            window = _num(args[1])
            if int(float(window)) < 1:
                raise NativeError(STATUS_SYNTAX, "delay 的滞后必须 ≥ 1")
            # 目标端没有 DELAY：滞后值 = 当前值 − 窗口差分（差分本身就是 x − lag(x)）。
            self.notes.append(f"delay(x,{window}) 展开为目标端的 (x - DELTA(x,{window}))")
            return f"(({inner}) - DELTA({inner}, {window}))"

        if name in NATIVE_EXT_OPS:
            return self._extension(name, NATIVE_EXT_OPS[name], args)

        if name == "avg":
            # 期初期末均值 (x_t + x_{t-n+1}) / 2，用差分恒等展开；n=1 时就是 x 本身
            if len(args) not in (1, 2):
                raise NativeError(STATUS_SYNTAX, "avg 需要 (x, n) 或只给 x")
            inner = self.emit(args[0])
            span = 2 if len(args) == 1 else int(float(_num(args[1])))
            if span <= 1:
                return inner
            self.notes.append(f"avg(x,{span}) 展开为目标端的 ((x + (x - DELTA(x,{span - 1}))) / 2)")
            return f"(({inner} + ({inner} - DELTA({inner}, {span - 1}))) / 2)"

        if name == "sqrt":
            # 目标端没有 SQRT，用幂运算表达：对非负输入恒等；负输入两端口径不同
            # （目标 signed_power 给负根，本库给缺失），由逐点比对兜底。
            if len(args) != 1:
                raise NativeError(STATUS_SYNTAX, "sqrt 只需要一个参数")
            self.notes.append("sqrt 降到目标端幂运算 (x ^ 0.5)：仅对非负输入等价，逐点比对为最终判据")
            return f"(({self.emit(args[0])}) ^ 0.5)"

        if name in ("min", "max"):
            self.missing.append(name)
            raise NativeError(STATUS_OP, f"目标端只有窗口 {name.upper()}，没有逐元素 {name}", [name])

        if name in MODEL_OPS:
            raise NativeError(STATUS_MODEL, f"{name} 属于模型/映射类实现，不是算子库能补的："
                                            f"需要先确定模型与输入口径")
        if name not in NATIVE_OPS:
            self.missing.append(name)
            raise NativeError(STATUS_OP, f"目标算子库没有 {name}", [name])
        target = NATIVE_OPS[name]

        if target in NATIVE_WINDOWED:
            if len(args) == 1:
                # 例：stddev(eps_est) 是同一时点的向量统计，目标端没有对应算子
                gap = NATIVE_EXT_OPS["vector_std" if target == "STD" else "vector_mean"][0]
                self.missing.append(gap)
                raise NativeError(STATUS_OP, f"{name} 无窗口时是向量统计，目标端没有 {gap}", [gap])
            if len(args) != 2:
                raise NativeError(STATUS_SYNTAX, f"{name} 需要 (x, d)")
            return f"{target}({self.emit(args[0])}, {_num(args[1])})"

        if target == "SCALE":
            # scale(x) 或 scale(x, a)：目标端 SCALE(x, a) 语义为 x·a/Σ|x|
            if len(args) not in (1, 2):
                raise NativeError(STATUS_SYNTAX, "scale 需要 (x) 或 (x, a)")
            a = _num(args[1]) if len(args) == 2 else "1"
            return f"SCALE({self.emit(args[0])}, {a})"

        if target == "RANK":
            if len(args) != 1:
                raise NativeError(STATUS_SYNTAX, "rank 只需要一个参数")
            return f"RANK({self.emit(args[0])})"

        if target in ("CORR", "COV"):
            if len(args) != 3:
                raise NativeError(STATUS_SYNTAX, "correlation 需要 (x, y, d)")
            return f"{target}({self.emit(args[0])}, {self.emit(args[1])}, {_num(args[2])})"

        if target == "REGBETA":
            if len(args) != 3:
                raise NativeError(STATUS_SYNTAX, "ols_slope 需要 (y, x, d)")
            return f"REGBETA({self.emit(args[0])}, {self.emit(args[1])}, {_num(args[2])})"

        if len(args) != 1:
            raise NativeError(STATUS_SYNTAX, f"{name} 只需要一个参数")
        return f"{target}({self.emit(args[0])})"

    def _extension(self, name: str, spec: tuple[str, str], args: list[ast.AST]) -> str:
        """目标现有词汇之外的算子：可用就落地，不可用就按缺口上报（名字给目标侧的名字）。"""
        target, shape = spec
        if not extension_available(target):
            self.missing.append(target)
            raise NativeError(STATUS_OP, f"目标端还没有 {target}（需要补算子）", [target])
        if shape == "group":
            if len(args) != 2:
                raise NativeError(STATUS_SYNTAX, f"{name} 需要 (x, 分组字段)")
            return f"{target}({self.emit(args[0])}, {group_field(args[1])})"
        if shape == "panel1":
            if len(args) != 1:
                raise NativeError(STATUS_SYNTAX, f"{name} 只需要一个参数")
            return f"{target}({self.emit(args[0])})"
        if shape == "elem2":
            if len(args) != 2:
                raise NativeError(STATUS_SYNTAX, f"{name} 需要两个参数")
            return f"{target}({self.emit(args[0])}, {self.emit(args[1])})"
        if shape == "windowed":
            if len(args) != 2:
                raise NativeError(STATUS_SYNTAX, f"{name} 需要 (x, d)")
            return f"{target}({self.emit(args[0])}, {_num(args[1])})"
        if shape == "reg2":
            if len(args) != 3:
                raise NativeError(STATUS_SYNTAX, f"{name} 需要 (y, x, d)")
            return f"{target}({self.emit(args[0])}, {self.emit(args[1])}, {_num(args[2])})"
        raise NativeError(STATUS_SYNTAX, f"未知形态 {shape}")


def to_native(expression: str, *, verify: bool = True) -> NativeLowering:
    """把规范表达式降级成目标公式；默认当场用目标编译器验证能否解析。"""
    text = clean(str(expression or ""))
    if not text:
        return NativeLowering(STATUS_EMPTY, reason="没有计算表达式")
    info = analyze(text)
    if info.error:
        return NativeLowering(STATUS_SYNTAX, expression=text, reason=info.error)

    lower = _Lower()
    try:
        formula = lower.emit(ast.parse(text, mode="eval"))
    except NativeError as exc:
        return NativeLowering(exc.status, expression=text, missing=exc.missing,
                              notes=lower.notes, reason=str(exc))

    if verify:
        try:
            upstream.compile_formula(formula)
        except upstream.UpstreamNotAvailable as exc:
            return NativeLowering(STATUS_PARSE, formula=formula, expression=text,
                                  notes=lower.notes, reason=f"上游不可用：{exc}")
        except Exception as exc:  # 目标解析器报错 = 我们的降级有缺陷
            return NativeLowering(STATUS_PARSE, formula=formula, expression=text,
                                  notes=lower.notes, reason=f"目标编译器拒绝：{exc}")

    return NativeLowering(STATUS_OK, formula=formula, expression=text, notes=lower.notes)


def required_columns(expression: str) -> list[str]:
    """目标面板需要提供哪些列：按目标端 field_map 的解析结果给，不自创别名。"""
    info = analyze(clean(expression))
    columns: list[str] = []
    for name in info.fields:
        if name in NATIVE_DERIVED:
            resolved = NATIVE_DERIVED[name]
        elif name in NATIVE_FIELDS:
            resolved = [NATIVE_FIELDS[name].lower()]
        else:
            resolved = [name]
        for column in resolved:
            if column not in columns:
                columns.append(column)
    return columns


def windows(expression: str) -> list[int]:
    info = analyze(clean(expression))
    values = sorted({int(number) for number in info.numbers if float(number).is_integer() and 0 < number < 3000})
    return values


FACTOR_HEADER = '''"""{display}（{slug}）—— 目标验证器原生公式提交。

原始表达式：{expression}
目标公式：{formula}
上游版本：{commit}
生成：factor-ops {version}

compute(panel) 直接调用目标仓库的 formula_compiler.compile_formula，因此计算走的是
目标自己的算子库，没有第二套实现。字段口径见 spec.json 的 required_fields。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from research_core.factor_lab.formula_compiler import compile_formula

FACTOR_NAME = {slug!r}
NATIVE_FORMULA = {formula!r}
REQUIRED_FIELDS = {required!r}

_ALPHA = None


def _alpha():
    global _ALPHA
    if _ALPHA is None:
        _ALPHA = compile_formula(NATIVE_FORMULA, alpha_name="_factor")
    return _ALPHA


def compute(panel):
    if not isinstance(panel, pd.DataFrame):
        raise TypeError("compute(panel) 需要长表面板 DataFrame")
    missing = [name for name in REQUIRED_FIELDS if name not in panel.columns]
    if missing:
        raise ValueError("输入面板缺列：" + ", ".join(missing))
    ordered = panel.sort_values(["code", "date"], kind="mergesort")
    values = _alpha()(ordered)
    return pd.Series(values, index=ordered.index).reindex(panel.index)
'''

TEST_FILE = '''"""{display}（{slug}）原生公式回归测试。

由 factor-ops 生成。黄金值是生成时用**目标编译器和目标算子库**在确定性面板上
算出的结果，容差 1e-9 相对量级；换上游版本后重跑必须一致，否则说明口径变了。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factor import NATIVE_FORMULA, REQUIRED_FIELDS, compute

CODES = ["stock_001", "stock_002", "stock_003", "stock_004"]
DATES = pd.bdate_range("2021-01-01", periods={periods})
#: None 表示目标 demo 面板没有该因子的输入列，黄金值留待真实面板生成
GOLDEN = {golden!r}


def _panel() -> pd.DataFrame:
    rows = []
    for index, code in enumerate(CODES):
        base = 10.0 + 3.0 * index
        for step, date in enumerate(DATES):
            close = base * (1 + 0.01 * np.sin(step / 3 + index))
            volume = 1_000_000 + 10_000 * step + 50_000 * index
            rows.append({{
                "date": date, "code": code,
                "open": close * 1.001, "high": close * 1.01, "low": close * 0.99,
                "close": close, "volume": volume, "amount": volume * close,
                "float_shares": 8.0e8, "turnover_rate": volume / 8.0e8,
            }})
    panel = pd.DataFrame(rows)
    ordered = panel.sort_values(["code", "date"], kind="mergesort")
    panel["returns"] = ordered.groupby("code", sort=False)["close"].pct_change().reindex(panel.index)
    panel["vwap"] = panel["amount"] / panel["volume"]
    index_close = panel.groupby("date")["close"].mean().sort_index()
    panel["index_returns"] = panel["date"].map(index_close.pct_change())
    return panel


class TestNativeFactor(unittest.TestCase):
    def test_formula_is_plain_gtja(self):
        self.assertIsInstance(NATIVE_FORMULA, str)
        self.assertTrue(NATIVE_FORMULA.strip())

    @unittest.skipUnless(GOLDEN, "目标 demo 面板没有该因子的输入列，需真实面板")
    def test_compute_covers_panel(self):
        panel = _panel()
        values = compute(panel)
        self.assertEqual(len(values), len(panel))
        self.assertGreater(int(values.notna().sum()), 0)

    def test_missing_column_fails_loudly(self):
        panel = _panel()
        available = [name for name in REQUIRED_FIELDS if name in panel.columns]
        if available:
            panel = panel.drop(columns=available)
        with self.assertRaises(ValueError):
            compute(panel)

    @unittest.skipUnless(GOLDEN, "目标 demo 面板没有该因子的输入列，需真实面板")
    def test_matches_pinned_golden(self):
        values = compute(_panel()).to_numpy(dtype=float)
        expected = np.array(GOLDEN, dtype=float)
        np.testing.assert_allclose(values, expected, rtol=1e-9, atol=1e-12, equal_nan=True)


if __name__ == "__main__":
    unittest.main()
'''


def _spec(record: dict, slug: str, lowering: NativeLowering, required: list[str],
          patch_ops: list[str] | None = None) -> dict:
    functions = analyze(lowering.expression).functions
    return {
        "factor_name": slug,
        "library": "custom",
        "version": "1.0.0",
        "display_name": record.get("name_cn") or slug,
        "factor_id": record.get("factor_id", ""),
        "source_document": (record.get("link_original") or record.get("data_source") or "").strip(),
        "formula": lowering.formula or lowering.expression,
        "description": (record.get("definition") or "").strip()[:400],
        "frequency": "day",
        "sample_scope": (record.get("coverage") or "").strip(),
        "required_fields": required,
        "parameters": {
            "windows": windows(lowering.expression),
            "min_periods": "full_window",
            "group_by": "code",
        },
        "preprocessing": ["复权收盘价（入参需已复权）", "停牌按缺失处理", "滚动窗口不足不填充"],
        "neutralization": [],
        "tags": [tag for tag in (record.get("category", ""), record.get("subcategory", "")) if tag],
        "notes": [
            f"目标公式：{lowering.formula}",
            *([f"依赖算子补丁：{', '.join(patch_ops)}；补丁合入目标仓库前不要在那边提交这条。"]
              if patch_ops else []),
            f"规范表达式：{lowering.expression}",
            *lowering.notes,
            "计算由目标仓库 formula_compiler + 算子库执行；本文件不含第二套算子实现。",
        ],
        "metadata": {
            "origin_factor_id": record.get("factor_id", ""),
            "calc_expr": lowering.expression,
            "native_formula": lowering.formula,
            "generator": f"factor-ops {__version__}",
            "target": TARGET_NAME,
            "upstream_commit": upstream.commit(),
            "windows": windows(lowering.expression),
            "functions": functions,
            "source_fields": analyze(lowering.expression).fields,
        },
    }


def history_days(expression: str) -> int:
    """测试面板要够长：最长的窗口 + 余量，否则长窗口因子在测试里恒为缺失。"""
    spans = windows(expression)
    return (max(spans) + 5) if spans else 60


def golden(expression: str, formula: str) -> list:
    """用目标编译器在固定面板上算一遍，作为提交测试的回归基准。"""
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415

    panel = golden_panel(history_days(expression))
    try:
        values = upstream.compile_formula(formula)(panel)
    except Exception as exc:
        raise NativeError(STATUS_PARSE, f"目标端算不出黄金值：{exc}") from exc
    series = pd.Series(values, index=panel.index)
    return [None if (math.isnan(v) or math.isinf(v)) else float(v) for v in series.to_numpy(dtype=float)]


def golden_panel(periods: int = 90):
    """与 test_factor.py 里 _panel() 完全一致的面板（两处必须同步）。"""
    import numpy as np
    import pandas as pd

    codes = ["stock_001", "stock_002", "stock_003", "stock_004"]
    dates = pd.bdate_range("2021-01-01", periods=periods)
    rows = []
    for index, code in enumerate(CODES):
        base = 10.0 + 3.0 * index
        for step, date in enumerate(dates):
            close = base * (1 + 0.01 * math.sin(step / 3 + index))
            volume = 1_000_000 + 10_000 * step + 50_000 * index
            rows.append({
                "date": date, "code": code,
                "open": close * 1.001, "high": close * 1.01, "low": close * 0.99,
                "close": close, "volume": volume, "amount": volume * close,
                "float_shares": 8.0e8, "turnover_rate": volume / 8.0e8,
            })
    panel = pd.DataFrame(rows)
    ordered = panel.sort_values(["code", "date"], kind="mergesort")
    panel["returns"] = ordered.groupby("code", sort=False)["close"].pct_change().reindex(panel.index)
    panel["vwap"] = panel["amount"] / panel["volume"]
    index_close = panel.groupby("date")["close"].mean().sort_index()
    panel["index_returns"] = panel["date"].map(index_close.pct_change())
    return panel


CODES = ["stock_001", "stock_002", "stock_003", "stock_004"]


@dataclass
class NativeBundle:
    status: str
    slug: str
    formula: str | None
    expression: str = ""
    files: dict[str, str] = field(default_factory=dict)
    required: list[str] = field(default_factory=list)
    reason: str = ""
    missing: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    requires_patch: list[str] = field(default_factory=list)

    @property
    def compiled(self) -> bool:
        return self.status == STATUS_OK and bool(self.files)


def compile_record(record: dict, *, with_golden: bool = True) -> NativeBundle:
    """一条字典记录 → 目标原生提交三文件。"""
    slug = slug_for(str(record.get("factor_id") or ""))
    # 与本库编译器共用同一套规范化（分红事件、加权合成、文本标签……），
    # 这样两条链路看到的是同一个公式，不会各自解释一遍。
    try:
        normalized, _ = lower(record)
    except Exception as exc:  # 规范化失败按语法问题处理
        return NativeBundle(STATUS_SYNTAX, slug, None, reason=f"规范化失败：{exc}")
    lowering = to_native(normalized)
    if not lowering.ok:
        return NativeBundle(lowering.status, slug, lowering.formula, reason=lowering.reason,
                            missing=lowering.missing, notes=lowering.notes,
                            expression=lowering.expression)

    info = analyze(lowering.expression)
    unresolved = sorted(set(info.unknown_fields))
    if unresolved:
        return NativeBundle(STATUS_FIELDS, slug, lowering.formula,
                            reason="字段未登记（需先补字段口径）：" + ", ".join(unresolved),
                            missing=unresolved, expression=lowering.expression)
    required = required_columns(lowering.expression)

    periods = history_days(lowering.expression)
    can_golden = set(required) <= set(golden_panel(periods).columns)
    values = golden(lowering.expression, lowering.formula) if (with_golden and can_golden) else None
    patch_ops = requires_patch(lowering.formula)
    display = record.get("name_cn") or slug
    files = {
        "factor.py": FACTOR_HEADER.format(display=display, slug=slug, formula=lowering.formula,
                                          expression=lowering.expression, commit=upstream.commit(),
                                          version=__version__, required=required),
        "spec.json": json.dumps(_spec(record, slug, lowering, required, patch_ops),
                                 ensure_ascii=False, indent=2) + "\n",
        "test_factor.py": TEST_FILE.format(display=display, slug=slug, golden=values,
                                          periods=periods, required=required),
    }
    return NativeBundle(STATUS_OK, slug, lowering.formula, expression=lowering.expression,
                        files=files, required=required,
                        notes=lowering.notes, requires_patch=patch_ops)