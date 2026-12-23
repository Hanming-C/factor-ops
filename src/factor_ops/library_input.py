"""因子库的公式列 → 编译器能读的规范表达式。

因子库里公式有两列：``calc_expr``（已经是我们的写法）和 ``formula_expr``（论文/平台的原始写法，
WorldQuant、GTJA、Qlib 各有一套）。编译器过去只认前者，于是新入库的因子全被当成"没有公式"。
本模块负责第二列的第一步转写：

* 符号与标点：``×`` ``÷`` ``√`` ``^`` 全角括号等；
* 算子名大小写与别名：``Ref`` → ``delay``、``Mean`` → ``ts_mean``（只映射本库已登记的名字，
  语义不确定的一律不动，交给缺口清单）。

**不做**的事：不猜三元 ``?:``、比较当值、``&&/||`` 的语义——这些要么改引擎要么改口径，
留给调用方按缺口处理。转写只做"同一个意思换个写法"，不改任何计算含义。
"""
from __future__ import annotations

import re

from .expr import ALIASES, FUNCTIONS

_SYMBOLS = {
    "×": "*", "·": "*", "÷": "/", "−": "-", "–": "-", "—": "-",
    "√": "sqrt", "（": "(", "）": ")", "，": ",", "；": ";", "％": "%",
}

_CALL = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)\s*\(")

#: 本库已登记名字 → 规范名（先把大小写不同的写法收进来；语义相同才映射）
_CANONICAL = {name.lower(): name for name in FUNCTIONS}
_CANONICAL.update({alias.lower(): alias for alias in ALIASES})

#: 平台写法 → 本库写法。只收**语义已核对**且本库已实现的同义名；
#: 语义不确定或本库没有的（cov / sma / wma / decay_linear …）留原样，进缺口清单。
PLATFORM_ALIASES = {
    "ref": "delay",          # WorldQuant / BRAIN：引用前 N 期
    "ts_delay": "delay",
    "mean": "ts_mean",
    "std": "ts_std",
    "stddev": "stddev",
    "sum": "ts_sum",
    "corr": "correlation",
    "ts_rank": "ts_rank",
    "delta": "delta",
    "indneutralize": "neutralize",
    "ln": "log",
}


def normalize_symbols(text: str) -> str:
    """把各家写法里的符号统一成 Python 运算符（``^`` 幂次除外，见返回值说明）。"""
    for source, target in _SYMBOLS.items():
        text = text.replace(source, target)
    return text.strip()


def rename_calls(text: str) -> tuple[str, list[str]]:
    """把已核对过的同义算子名换成本库规范名；返回（新文本，未识别的调用名）。"""
    unknown: list[str] = []

    def replace(match: re.Match[str]) -> str:
        original = match.group(1)
        lowered = original.lower()
        if lowered in PLATFORM_ALIASES:
            return f"{PLATFORM_ALIASES[lowered]}("
        if lowered in _CANONICAL:
            return f"{_CANONICAL[lowered]}("
        if lowered in {"if", "greater", "less", "power", "signedpower", "quantile",
                       "slope", "idxmax", "idxmin", "ts_argmax", "ts_argmin", "product",
                       "ema", "variance", "skewness", "kurtosis", "rsquare", "resi",
                       "sharperatio", "rolling_ols_beta"}:
            unknown.append(lowered)  # 已知是算子，但本库还没实现
            return match.group(0)
        unknown.append(lowered)
        return match.group(0)

    return _CALL.sub(replace, text), sorted(set(unknown))


def to_canonical(text: str) -> tuple[str, list[str]]:
    """因子库公式列 → 本库规范写法。返回（转写文本，仍需处理的调用名）。"""
    normalized = normalize_symbols(text or "")
    return rename_calls(normalized)
