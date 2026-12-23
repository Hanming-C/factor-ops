"""把我们 DSL 的表达式编译成**自包含**的 Python 代码（用于生成提交流程里的 factor.py）。

生成物只依赖 numpy / pandas，不 import factor_ops —— 因为提交侧的 CI 会直接
import 那个文件，不能让它反过来依赖我们的包。

生成语义与 factor_ops.expr.evaluate 完全一致（tests/test_codegen.py 逐点锁死）。
"""
from __future__ import annotations

import ast
import inspect
from .stats_ops import _multi_residual
from dataclasses import dataclass

from .expr import ExprError, clean, canonical
from .fields import known

RUNTIME = '''from __future__ import annotations

import math

import numpy as np
import pandas as pd


ALIASES = {"amount": ("amount", "total_turnover", "value_traded"),
           "turn": ("turn", "turnover_rate"), "float_shares": ("circulation_a",)}


def _prepare(panel: pd.DataFrame, columns) -> pd.DataFrame:
    """补齐派生字段与常见别名，让生成物在「只有 OHLCV」的面板上也能跑。"""
    data = panel.copy()
    for name in columns:
        if name in data.columns:
            continue
        for alias in ALIASES.get(name, ()):  # amount / turn 的别名
            if alias in data.columns:
                data[name] = data[alias]
                break
    if "returns" in columns and "returns" not in data.columns:
        ordered = data.sort_values(["code", "date"], kind="mergesort")
        returns = ordered.groupby("code", sort=False)["close"].pct_change()
        if "is_suspended" in ordered.columns:
            returns = returns.mask(ordered["is_suspended"].fillna(False).astype(bool))
        data["returns"] = returns.reindex(data.index)
    if "vwap" in columns and "vwap" not in data.columns and {"amount", "volume"} <= set(data.columns):
        data["vwap"] = data["amount"] / data["volume"].replace(0, np.nan)
    missing = [name for name in columns if name not in data.columns]
    if missing:
        raise KeyError("E_MISSING_FIELD: 缺少字段 " + str(missing))
    return data


def _frame(panel: pd.DataFrame, columns) -> pd.DataFrame:
    panel = _prepare(panel, list(columns))
    frame = panel.loc[:, ["date", "code", *columns]].copy()
    frame["date"] = pd.to_datetime(frame["date"]).dt.normalize()
    frame["code"] = frame["code"].astype(str)
    for column in columns:
        if pd.api.types.is_numeric_dtype(panel[column]):
            frame[column] = pd.to_numeric(panel[column], errors="coerce")
    if "is_suspended" in panel.columns:
        frame["is_suspended"] = panel.loc[frame.index, "is_suspended"].fillna(False).astype(bool)
    return frame.sort_values(["code", "date"], kind="mergesort")


def _align(values: pd.Series, panel: pd.DataFrame) -> pd.Series:
    return pd.Series(values.to_numpy(dtype="float64"), index=values.index).reindex(panel.index).astype("float64")


def _shift(frame, values, periods):
    return values.groupby(frame["code"], sort=False).shift(int(periods))


def _roll(frame, values, window, how, **kwargs):
    window = int(window)
    grouped = values.groupby(frame["code"], sort=False)
    rolled = getattr(grouped.rolling(window, min_periods=window), how)(**kwargs)
    rolled.index = rolled.index.droplevel(0)
    return rolled.reindex(frame.index)


def _returns(frame):
    returns = frame.groupby("code", sort=False)["close"].pct_change()
    if "is_suspended" in frame.columns:
        returns = returns.mask(frame["is_suspended"].to_numpy())
    return returns


def _covariance(frame, x, y, window):
    result = pd.Series(np.nan, index=frame.index)
    for _, group in frame.groupby("code", sort=False):
        idx = group.index
        result.loc[idx] = x.loc[idx].rolling(window).cov(y.loc[idx], ddof=1)
    return result


def _scale(frame, x, a=1.):
    total = x.abs().groupby(frame["date"]).transform("sum")
    return (x * a / total.where(total > 0)).where(total > 0, x * 0.)


def _reduce(frame, x, d, product):
    def reduce(values):
        return np.prod(values) if product else np.average(values, weights=np.arange(1, d + 1))
    return x.groupby(frame["code"]).transform(lambda c: c.rolling(d).apply(reduce, raw=True))


def _corr(frame, x, y, window):
    mean_x = _roll(frame, x, window, "mean")
    mean_y = _roll(frame, y, window, "mean")
    cov = _roll(frame, x * y, window, "mean") - mean_x * mean_y
    var_x = _roll(frame, x * x, window, "mean") - mean_x * mean_x
    var_y = _roll(frame, y * y, window, "mean") - mean_y * mean_y
    denominator = np.sqrt((var_x * var_y).clip(lower=0.0))
    return cov / denominator.where(denominator > 0)


def _ols_parts(frame, y, x, window):
    mean_y = _roll(frame, y, window, "mean")
    mean_x = _roll(frame, x, window, "mean")
    cov = _roll(frame, y * x, window, "mean") - mean_y * mean_x
    var_x = _roll(frame, x * x, window, "mean") - mean_x * mean_x
    var_y = _roll(frame, y * y, window, "mean") - mean_y * mean_y
    beta = cov / var_x.where(var_x > 0)
    return beta, mean_y - beta * mean_x, var_y, var_x


def _ols_slope(frame, y, x, window):
    return _ols_parts(frame, y, x, window)[0]


def _ols_resid(frame, y, x, window):
    beta, alpha, _, _ = _ols_parts(frame, y, x, window)
    return y - (alpha + beta * x)


def _resid_std(frame, y, x, window):
    beta, _, var_y, var_x = _ols_parts(frame, y, x, window)
    return np.sqrt((var_y - beta * beta * var_x).clip(lower=0.0))


def _rank(frame, values):
    return values.groupby(frame["date"]).rank(method="average", pct=True)


def _zscore(frame, values):
    grouped = values.groupby(frame["date"])
    count = grouped.transform("count")
    mean = grouped.transform("mean")
    std = grouped.transform(lambda column: column.std(ddof=0))
    return ((values - mean) / std.where(std > 0)).where(count >= 2)


def _winsorize(frame, values, lower, upper):
    grouped = values.groupby(frame["date"])
    low = grouped.transform(lambda column: column.quantile(lower))
    high = grouped.transform(lambda column: column.quantile(upper))
    return values.clip(lower=low, upper=high)


def _group_transform(frame, values, group, how):
    labels = frame[group].astype("object")
    key = pd.DataFrame({"date": frame["date"], "group": labels, "value": values})
    result = getattr(key.groupby(["date", "group"], dropna=True)["value"], "transform")(how)
    return result.where(labels.notna())


def _group_rank(frame, values, group):
    labels = frame[group].astype("object")
    key = pd.DataFrame({"date": frame["date"], "group": labels, "value": values})
    ranked = key.groupby(["date", "group"], dropna=True)["value"].rank(method="average", pct=True)
    return ranked.where(labels.notna())


def _sqrt(values):
    if np.isscalar(values):
        return np.sqrt(values) if values >= 0 else np.nan
    return np.sqrt(values.where(values >= 0))


def _log(values):
    if np.isscalar(values):
        return math.log(values) if values > 0 else np.nan
    return np.log(values.where(values > 0))


def _vector(series, op):
    def reduce_row(row):
        if not isinstance(row, (list, tuple, np.ndarray)):
            if pd.isna(row):
                return np.nan
            raise ValueError("expected a vector: " + op)
        arr = np.asarray(row, dtype=float)
        if arr.ndim != 1 or (op == "peer_median25" and len(arr) != 25):
            raise ValueError("vector length: " + op)
        if not len(arr) or not np.isfinite(arr).all():
            return np.nan
        if op == "peer_median25":
            return np.median(arr)
        return np.mean(arr) if op == "vector_mean" else np.std(arr,ddof=0)
    return series.map(reduce_row).astype(float)


def _max2(a, b):
    with np.errstate(invalid="ignore"):
        return pd.Series(np.maximum(np.asarray(a, dtype="float64"), np.asarray(b, dtype="float64")),
                         index=getattr(a, "index", None))


def _min2(a, b):
    with np.errstate(invalid="ignore"):
        return pd.Series(np.minimum(np.asarray(a, dtype="float64"), np.asarray(b, dtype="float64")),
                         index=getattr(a, "index", None))
'''

RUNTIME += "\n" + inspect.getsource(_multi_residual)

ROLLING = {"ts_mean": "mean", "ts_max": "max", "ts_min": "min", "ts_sum": "sum", "ts_median": "median"}
GROUP_FIELDS = ("industry", "sector")


@dataclass
class Generated:
    fields: list[str]
    groups: list[str]
    body: list[str]


class _Generator:
    def __init__(self):
        self.statements: list[str] = []
        self.fields: list[str] = []
        self.groups: list[str] = []
        self._counter = 0

    def _var(self) -> str:
        self._counter += 1
        return f"_v{self._counter}"

    def _emit(self, expression: str) -> str:
        name = self._var()
        self.statements.append(f"    {name} = {expression}")
        return name

    def gen(self, node) -> str:
        if isinstance(node, ast.Expression):
            return self.gen(node.body)
        if isinstance(node, ast.Constant):
            return repr(node.value)
        if isinstance(node, ast.Name):
            if not known(node.id):
                raise ExprError("E_UNKNOWN_FIELD", "字段未登记：" + node.id)
            if node.id in GROUP_FIELDS:
                self.groups.append(node.id)
                return f'df["{node.id}"]'
            self.fields.append(node.id)
            return f'df["{node.id}"]'
        if isinstance(node, ast.UnaryOp):
            return self._emit(f"-{self.gen(node.operand)}")
        if isinstance(node, ast.BinOp):
            left, right = self.gen(node.left), self.gen(node.right)
            operator = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}.get(type(node.op))
            if operator is None:
                raise ExprError("E_SYNTAX", "只支持 + - * /")
            return self._emit(f"{left} {operator} {right}")
        if isinstance(node, ast.Call):
            name = getattr(node.func, "id", "")
            arguments = [self.gen(argument) for argument in node.args]
            if node.keywords:
                raise ExprError("E_BAD_PARAM", "须先转换命名参数")
            return self._call(canonical(name), arguments)
        raise ExprError("E_SYNTAX", "不支持的语法节点：" + type(node).__name__)

    def _call(self, name: str, args: list[str]) -> str:
        if name in ("ts_mean", "ts_max", "ts_min", "ts_sum", "ts_median"):
            return self._emit(f'_roll(df, {args[0]}, {args[1]}, "{ROLLING[name]}")')
        if name in ("ts_std", "stddev"):
            extra = f", ddof={args[2]}" if len(args) > 2 else ", ddof=0"
            return self._emit(f'_roll(df, {args[0]}, {args[1]}, "std"{extra})')
        if name == "ts_rank":
            return self._emit(f"_roll(df, {args[0]}, {args[1]}, \"rank\", pct=True)")
        if name == "delay":
            return self._emit(f"_shift(df, {args[0]}, {args[1]})")
        if name == "delta":
            base = self._emit(f"_shift(df, {args[0]}, {args[1]})")
            return self._emit(f"{args[0]} - {base}")
        if name == "avg":
            base = self._emit(f"_shift(df, {args[0]}, int({args[1]}) - 1)")
            return self._emit(f"({args[0]} + {base}) / 2.0")
        if name in ("ts_product", "decay_linear"):
            return self._emit(f"_reduce(df, {args[0]}, {args[1]}, {name == 'ts_product'})")
        if name in ("scale", "covariance"):
            return self._emit(f"_{name}(df, {', '.join(args)})")
        if name == "correlation":
            return self._emit(f"_corr(df, {args[0]}, {args[1]}, {args[2]})")
        if name == "multi_resid":
            return self._emit(f"_multi_residual(df, {args[0]}, {args[1]}, {args[2]})")
        if name == "ols_slope":
            return self._emit(f"_ols_slope(df, {args[0]}, {args[1]}, {args[2]})")
        if name == "ols_resid":
            return self._emit(f"_ols_resid(df, {args[0]}, {args[1]}, {args[2]})")
        if name == "resid_std":
            return self._emit(f"_resid_std(df, {args[0]}, {args[1]}, {args[2]})")
        if name in ("vector_mean", "vector_std", "peer_median25"):
            return self._emit(f"_vector({args[0]}, {name!r})")
        if name == "ts_count":
            return self._emit(f'_roll(df, {args[0]}.notna().astype("float64"), {args[1]}, "sum")')
        if name == "rank":
            return self._emit(f"_rank(df, {args[0]})")
        if name == "zscore":
            return self._emit(f"_zscore(df, {args[0]})")
        if name == "winsorize":
            lower = args[1] if len(args) > 1 else "0.01"
            upper = args[2] if len(args) > 2 else "0.99"
            return self._emit(f"_winsorize(df, {args[0]}, {lower}, {upper})")
        if name in ("industry_mean", "industry_median"):
            how = "mean" if name == "industry_mean" else "median"
            group = args[1] if len(args) > 1 else 'df["industry"]'
            return self._emit(f"_group_transform(df, {args[0]}, {self._group_name(group)}, \"{how}\")")
        if name == "group_rank":
            group = args[1] if len(args) > 1 else 'df["industry"]'
            return self._emit(f"_group_rank(df, {args[0]}, {self._group_name(group)})")
        if name == "neutralize":
            group = args[1] if len(args) > 1 else 'df["industry"]'
            mean = self._emit(f"_group_transform(df, {args[0]}, {self._group_name(group)}, \"mean\")")
            return self._emit(f"{args[0]} - {mean}")
        if name in ("abs", "sqrt", "log", "sign"):
            function = {"abs": "_abs", "sqrt": "_sqrt", "log": "_log", "sign": "_sign"}[name]
            if name == "abs":
                return self._emit(f"{args[0]}.abs()")
            if name == "sign":
                return self._emit(f"np.sign({args[0]})")
            return self._emit(f"{function}({args[0]})")
        if name in ("max", "min"):
            function = "_max2" if name == "max" else "_min2"
            return self._emit(f"{function}({args[0]}, {args[1]})")
        raise ExprError("E_UNKNOWN_OP", "算子未登记：" + name)

    def _group_name(self, group_expression: str) -> str:
        if group_expression.startswith('df["') and group_expression.endswith('"]'):
            return repr(group_expression[4:-2])
        raise ExprError("E_BAD_PARAM", "分组参数必须是字段名")


def generate(expr: str) -> Generated:
    tree = ast.parse(clean(expr), mode="eval")
    generator = _Generator()
    result = generator.gen(tree)
    return Generated(fields=sorted(set(generator.fields)), groups=sorted(set(generator.groups)),
                     body=[*generator.statements, f"    return _align({result}, panel)"])


def to_python(expr: str, function_name: str = "compute") -> str:
    generated = generate(expr)
    columns = [*generated.fields, *generated.groups]
    header = [f"def {function_name}(panel: pd.DataFrame) -> pd.Series:",
              f'    df = _frame(panel, {columns!r})']
    return "\n".join([*header, *generated.body])