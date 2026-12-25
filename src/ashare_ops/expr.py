"""最小表达式语言：语法树白名单求值。

只支持四则运算、括号、一元负号、数值常量、字段名与登记函数。
不 eval 任意 Python：逐个节点比对白名单，未登记的名字一律报错。
"""
from __future__ import annotations

import ast
from dataclasses import dataclass, field as dc_field

import numpy as np
import pandas as pd

from . import cross_ops, group_ops, logic_ops, math_ops, stats_ops, time_ops
from .fields import known
from .panel import Context, ContractError

import json
from importlib.resources import files
from . import extra_ops

CATALOG = json.loads(files(__package__).joinpath('registry.json').read_text(encoding='utf-8'))
ALIASES = {alias: name for name, spec in CATALOG['operators'].items()
           for alias in spec.get('aliases', [])}

FUNCTIONS = {
    "covariance": extra_ops.covariance,
    "decay_linear": extra_ops.decay_linear,
    "scale": extra_ops.scale,
    "ts_product": extra_ops.ts_product,
    "multi_resid": stats_ops.multi_resid,
    "vector_mean": stats_ops.vector_mean,
    "vector_std": stats_ops.vector_std,
    "peer_median25": stats_ops.peer_median25,
    "delay": time_ops.delay,
    "delta": time_ops.delta,
    "ts_mean": time_ops.ts_mean,
    "ts_std": time_ops.ts_std,

    "ts_max": time_ops.ts_max,
    "ts_min": time_ops.ts_min,
    "ts_sum": time_ops.ts_sum,
    "ema": time_ops.ema,
    "sma": time_ops.sma,
    "ts_quantile": time_ops.ts_quantile,
    "ts_argmax": time_ops.ts_argmax,
    "ts_argmin": time_ops.ts_argmin,
    "cum_sum": time_ops.cum_sum,
    "ols_rsquare": stats_ops.ols_rsquare,
    "ts_var": stats_ops.ts_var,
    "ts_mad": stats_ops.ts_mad,
    "ts_slope": stats_ops.ts_slope,
    "ts_resi": stats_ops.ts_resi,
    "ts_rsquare": stats_ops.ts_rsquare,
    "ts_skew": stats_ops.ts_skew,
    "ts_kurt": stats_ops.ts_kurt,
    "pow": math_ops.power,
    "signed_power": math_ops.signed_power,
    "greater": logic_ops.greater,
    "less": logic_ops.less,
    "if_else": logic_ops.if_else,
    "abs": math_ops.absolute,
    "sqrt": math_ops.sqrt,
    "log": math_ops.log,
    "sigmoid": math_ops.sigmoid,
    "max": math_ops.maximum,
    "min": math_ops.minimum,
    "ols_slope": stats_ops.ols_slope,
    "ols_resid": stats_ops.ols_resid,
    "correlation": stats_ops.correlation,
    "ts_median": stats_ops.ts_median,
    "resid_std": stats_ops.resid_std,
    "ts_count": stats_ops.ts_count,
    "avg": time_ops.avg,
    "ts_rank": time_ops.ts_rank,
    "sign": math_ops.sign,
    "winsorize": cross_ops.winsorize,
    "industry_mean": group_ops.industry_mean,
    "industry_median": group_ops.industry_median,
    "neutralize": group_ops.neutralize,
    "group_rank": group_ops.group_rank,
    "rank": cross_ops.rank,
    "zscore": cross_ops.zscore,
}
# 别名一律指向规范算子的同一个实现（登记别名 ≠ 新增算子）
for _alias, _target in ALIASES.items():
    FUNCTIONS.setdefault(_alias, FUNCTIONS[_target])

# 滚动类算子，以及「窗口」在参数里的位置（ols_* / correlation 的窗口是第 3 个参数）
ROLLING_WINDOW_INDEX = {
    "ts_mean": 1, "ts_std": 1, "stddev": 1, "ts_max": 1, "ts_min": 1, "ts_sum": 1,
    "multi_resid": 2, "ts_median": 1, "ols_slope": 2, "ols_resid": 2, "correlation": 2, "resid_std": 2,
    "ts_count": 1, "count": 1, "avg": 1, "ts_rank": 1,
    "covariance": 2, "decay_linear": 1, "ts_product": 1,
    "ema": 1, "sma": 1, "ts_quantile": 1, "ts_argmax": 1, "ts_argmin": 1, "ols_rsquare": 2,
    "ts_var": 1, "ts_skew": 1, "ts_kurt": 1, "ts_mad": 1,
    "ts_slope": 1, "ts_resi": 1, "ts_rsquare": 1,
}
for alias, target in ALIASES.items():
    if target in ROLLING_WINDOW_INDEX:
        ROLLING_WINDOW_INDEX[alias] = ROLLING_WINDOW_INDEX[target]
if set(FUNCTIONS) != set(CATALOG['aliases']):
    raise RuntimeError('算子与注册表不一致，请执行 tools/build_registry.py')
ROLLING_FUNCTIONS = tuple(ROLLING_WINDOW_INDEX)
# 外部公式的大小写不统一（Ref / ref / REF），逐个小写建表兜底；规范名优先
_LOWER = {name.lower(): name for name in sorted(FUNCTIONS)}
_LOWER.update({name.lower(): name for name in sorted(CATALOG["operators"])})


def canonical(name: str) -> str:
    """别名 → 规范名（大小写不敏感；都不认识就原样返回）。"""
    if name in ALIASES:
        return ALIASES[name]
    lower = name.lower()
    if lower in ALIASES:
        return ALIASES[lower]
    return _LOWER.get(lower, name)


def lookup(name: str) -> str | None:
    """表达式里的函数名 → FUNCTIONS 的键；大小写与别名都归一，认不出返回 None。"""
    if name in FUNCTIONS:
        return name
    return _LOWER.get(name.lower())


def window_argument(name: str) -> int:
    """返回算子的窗口参数下标；非滚动算子返回 -1。"""
    return ROLLING_WINDOW_INDEX.get(name, -1)


class ExprError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(code + ": " + message)
        self.code = code
        self.message = message


@dataclass
class ExprInfo:
    functions: list = dc_field(default_factory=list)
    fields: list = dc_field(default_factory=list)
    numbers: list = dc_field(default_factory=list)
    unknown_functions: list = dc_field(default_factory=list)
    unknown_fields: list = dc_field(default_factory=list)
    error: str | None = None


def clean(expr: str) -> str:
    """去掉行尾注释与多余空白；注释里的函数名不参与统计。"""
    return expr.split("#", 1)[0].strip()


def _scan(node, info: ExprInfo) -> None:
    """递归扫描：函数名只进 functions，不作为字段统计。"""
    if isinstance(node, ast.Expression):
        _scan(node.body, info)
    elif isinstance(node, ast.Call):
        name = getattr(node.func, "id", None)
        if name is None:
            info.error = "E_SYNTAX: 只允许直接函数调用"
            return
        resolved = lookup(name)
        (info.functions if resolved else info.unknown_functions).append(resolved or name)
        for argument in node.args:
            _scan(argument, info)
    elif isinstance(node, ast.Name):
        (info.fields if known(node.id) else info.unknown_fields).append(node.id)
    elif isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            info.error = "E_SYNTAX: 只允许数值常量"
            return
        info.numbers.append(node.value)
    elif isinstance(node, ast.UnaryOp):
        _scan(node.operand, info)
    elif isinstance(node, ast.BinOp):
        _scan(node.left, info)
        _scan(node.right, info)
    elif isinstance(node, ast.Compare):
        _scan(node.left, info)
        for comparator in node.comparators:
            _scan(comparator, info)
    else:
        info.error = "E_SYNTAX: 不支持的语法节点 " + type(node).__name__


def analyze(expr: str) -> ExprInfo:
    info = ExprInfo()
    text = clean(expr)
    if not text:
        info.error = "E_EMPTY"
        return info
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as error:
        info.error = "E_SYNTAX: " + str(error.msg)
        return info
    _scan(tree, info)
    info.numbers = sorted(info.numbers)
    info.functions = sorted(set(info.functions))
    info.fields = sorted(set(info.fields))
    info.unknown_functions = sorted(set(info.unknown_functions))
    info.unknown_fields = sorted(set(info.unknown_fields))
    return info


def _eval(node, ctx: Context):
    if isinstance(node, ast.Expression):
        return _eval(node.body, ctx)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ExprError("E_SYNTAX", "只允许数值常量")
        # 整数保持 int：窗口与滞后步长必须能被算子当作整数校验
        return node.value
    if isinstance(node, ast.Name):
        if not known(node.id):
            raise ExprError("E_UNKNOWN_FIELD", "字段未登记：" + node.id)
        raw = ctx.raw(node.id)
        # 分类字段（如 industry）原样返回给分组算子，不强行转数值
        if pd.api.types.is_numeric_dtype(raw):
            return pd.to_numeric(raw, errors="coerce").astype("float64")
        return raw
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        value = _eval(node.operand, ctx)
        return -value if np.isscalar(value) else (-value if isinstance(value, pd.Series) else -float(value))
    if isinstance(node, ast.BinOp):
        left, right = _eval(node.left, ctx), _eval(node.right, ctx)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            return left / right
        comparisons = {ast.Gt: ">", ast.GtE: ">=", ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==", ast.NotEq: "!="}
        if type(node.op) in comparisons:
            return logic_ops.compare(ctx, left, right, comparisons[type(node.op)])
        raise ExprError("E_SYNTAX", "只支持 + - * / 与比较运算")
    if isinstance(node, ast.Compare):
        left = _eval(node.left, ctx)
        for operator, comparator in zip(node.ops, node.comparators):
            right = _eval(comparator, ctx)
            symbols = {ast.Gt: ">", ast.GtE: ">=", ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==", ast.NotEq: "!="}
            if type(operator) not in symbols:
                raise ExprError("E_SYNTAX", "不支持的比较运算")
            left = logic_ops.compare(ctx, left, right, symbols[type(operator)])
        return left
    if isinstance(node, ast.Call):
        raw = getattr(node.func, "id", None)
        name = lookup(raw) if raw else None
        if not name:
            raise ExprError("E_UNKNOWN_OP", "算子未登记：" + str(raw))
        if node.keywords:
            raise ExprError("E_BAD_PARAM", "须先转换命名参数")
        arguments = [_eval(argument, ctx) for argument in node.args]
        try:
            return FUNCTIONS[name](ctx, *arguments)
        except ContractError as error:
            raise ExprError("E_BAD_PARAM", str(error)) from error
    raise ExprError("E_SYNTAX", "不支持的语法节点：" + type(node).__name__)


def evaluate(expr: str, ctx: Context) -> pd.Series:
    text = clean(expr)
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as error:
        raise ExprError("E_SYNTAX", str(error.msg)) from error
    try:
        result = _eval(tree, ctx)
    except ContractError as error:
        message = str(error)
        code, _, rest = message.partition(":")
        raise ExprError(code.strip() or "E_CONTRACT", rest.strip() or message) from error
    if not isinstance(result, pd.Series):
        raise ExprError("E_DEGENERATE", "表达式结果不是序列（得到标量）")
    return result.astype("float64").reindex(ctx.panel.index)