"""因子库的公式列 → 编译器能读的规范表达式。

因子库里公式有两列：``calc_expr``（已经是我们的写法）和 ``formula_expr``（论文/平台的原始写法，
WorldQuant、GTJA、Qlib 各有一套）。编译器过去只认前者，于是新入库的因子全被当成"没有公式"。
本模块负责第二列的第一步转写：

* 符号与标点：``×`` ``÷`` ``√`` ``^`` 全角括号等；
* 算子名大小写与别名：``Ref`` → ``delay``、``Mean`` → ``ts_mean``（只映射本库已登记的名字，
  语义不确定的一律不动，交给缺口清单）。

* 字段与写法：`$close` 去 `$`、`CLOSE → close`、`ADV20 → ts_mean(amount, 20)`、`IndClass.industry → industry`、
  三元 `cond ? a : b → if_else(cond, a, b)`、`|| / && → max / min`（比较结果是 1/0，取大取小即或且）。

**不做**的事：不改任何计算含义，也不猜没登记的名字——认不出的字段、算子、指标原样留下，
进缺口清单。

第二层是**指标展开**：``ATR($close, $high, $low, 10)`` 这类平台指标按名字与位置参数绑定成
本库表达式（定义在 ``ashare_ops.indicators``）。口径待确认的条目拒绝展开，宁可报缺口。
"""
from __future__ import annotations

import re

from ashare_ops import indicators

from .expr import ALIASES, FUNCTIONS
from .fields import FIELD_CONTRACT

_SYMBOLS = {
    "×": "*", "·": "*", "÷": "/", "−": "-", "–": "-", "—": "-",
    "√": "sqrt", "（": "(", "）": ")", "，": ",", "；": ";", "％": "%",
    # 全角/中文标点：只做「字形→ASCII」的一对一替换，不解释含义
    "＝": "=", "、": ",", "：": ":", "＞": ">", "＜": "<", "＋": "+", "－": "-",
    "「": " ", "」": " ", "『": " ", "』": " ", "【": " ", "】": " ",
}

#: 平台大写字段名 → 本库登记字段名（只收已登记字段；没登记的不猜）
_FIELDS = {name.upper(): name for name in FIELD_CONTRACT}
_FIELDS.update({"RET": "returns", "RETURN": "returns", "BENCHMARK": "index_returns",
                "MARKET_CAP": "cap", "MKT_CAP": "cap", "TURNOVER": "turn"})
_FIELD_TOKEN = re.compile(r"(?<![A-Za-z0-9_.])([A-Z][A-Z0-9_]{1,24})(?!\s*\()")

#: 同一字段的平台叫法 → 本库登记名。只收字面同义的写法；带口径选择的（如 ``ret_1m``、
#: ``volatility_3m``）不在这里，留在缺口清单里等确认。
_FIELD_SYNONYMS = {
    "daily_return": "returns", "dailyret": "returns", "ret": "returns",
    "stock_return": "returns", "market_return": "index_returns", "benchmark_return": "index_returns",
    "net_profit_ttm": "np_ttm", "netprofit_ttm": "np_ttm", "revenue_ttm": "rev_ttm",
    "assets": "ta", "total_assets": "ta", "total_liability": "total_liab", "liabilities": "total_liab",
    "total_equity": "equity", "book_value": "equity", "market_cap": "cap", "mktcap": "cap",
    "cash_flow_ttm": "cfo_ttm", "cfo": "cfo_ttm", "turnover": "turn",
}
_SYNONYM_TOKEN = re.compile(r"(?<![A-Za-z0-9_.])([a-z][a-z0-9_]{2,24})(?!\s*\()")

#: 平台写法 ``ADV20`` = 过去 20 日的日均成交额（WorldQuant 定义，落在 amount 上）
_ADV = re.compile(r"(?<![A-Za-z0-9_])(?:ADV|adv)(\d+)\b")
_INDCLASS = re.compile(r"IndClass\.([A-Za-z_][A-Za-z0-9_]*)")

_CALL = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)\s*\(")

#: 本库已登记名字 → 规范名。规范名优先，别名只在没有同名规范名时参与归一，
#: 否则 ``Rank`` 这类别名会把 ``rank`` 反写成大写，下游按规范名匹配的规则就全部失效。
_CANONICAL = {name.lower(): name for name in set(FUNCTIONS) - set(ALIASES)}
for _alias in ALIASES:
    # 别名一律归到它自己的小写写法（Slope → slope）；指向哪个规范算子由引擎的别名表决定
    _CANONICAL.setdefault(_alias.lower(), _alias.lower())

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
        unknown.append(lowered)
        return match.group(0)

    return _CALL.sub(replace, text), sorted(set(unknown))


_FIELD_PREFIX = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)")


def strip_field_prefix(text: str) -> str:
    """``$close`` / ``$high`` 这类平台字段记号去掉 ``$``。"""
    return _FIELD_PREFIX.sub(r"\1", text)


def normalize_fields(text: str) -> str:
    """平台字段记号归一：大写字段名 → 登记名、``ADVn`` → 成交额 n 日均值、``IndClass.x`` → ``x``。

    只动已经登记或能明确对应到登记字段的名字：认不出的（如 ``sector``）原样留着，
    由字段契约报「未登记字段」——那才是真实的缺数据，不能靠改名糊过去。
    """
    def replace_field(match: re.Match[str]) -> str:
        return _FIELDS.get(match.group(1), match.group(1))

    text = _ADV.sub(lambda match: f"ts_mean(amount, {match.group(1)})", text)
    text = _INDCLASS.sub(r"\1", text)
    text = _FIELD_TOKEN.sub(replace_field, text)
    # 小写同义写法只在「后面不是括号」时替换，避免动到算子名
    return _SYNONYM_TOKEN.sub(
        lambda match: _FIELD_SYNONYMS.get(match.group(1).lower(), match.group(1)), text)


def _operand_left(text: str, index: int) -> tuple[int, int]:
    """取 ``index`` 左边那个操作数的区间（含括号组或裸标识符）。"""
    position = index - 1
    while position >= 0 and text[position].isspace():
        position -= 1
    if position >= 0 and text[position] == ")":
        depth = 0
        start = position
        while start >= 0:
            if text[start] == ")":
                depth += 1
            elif text[start] == "(":
                depth -= 1
                if depth == 0:
                    break
            start -= 1
        return start, position
    while position >= 0 and (text[position].isalnum() or text[position] in "._"):
        position -= 1
    return position + 1, index - 1


def _operand_right(text: str, index: int) -> tuple[int, int]:
    """取 ``index`` 右边那个操作数的区间（允许一元负号开头）。"""
    position = index + 1
    while position < len(text) and text[position].isspace():
        position += 1
    sign = position
    if position < len(text) and text[position] in "+-":
        position += 1
        while position < len(text) and text[position].isspace():
            position += 1
    if position < len(text) and text[position] == "(":
        depth = 0
        end = position
        while end < len(text):
            if text[end] == "(":
                depth += 1
            elif text[end] == ")":
                depth -= 1
                if depth == 0:
                    return sign, end
            end += 1
        raise ValueError("括号不配对")
    end = position
    while end < len(text) and (text[end].isalnum() or text[end] in "._"):
        end += 1
    probe = end
    while probe < len(text) and text[probe].isspace():
        probe += 1
    if probe < len(text) and text[probe] == "(":
        # 函数调用也是操作数：``stddev(returns, 20)`` 要连参数表一起取走
        depth = 0
        while probe < len(text):
            if text[probe] == "(":
                depth += 1
            elif text[probe] == ")":
                depth -= 1
                if depth == 0:
                    return sign, probe
            probe += 1
        raise ValueError("括号不配对")
    return sign, end - 1


def replace_ternary(text: str) -> str:
    """``cond ? a : b`` → ``if_else(cond, a, b)``（逐层由内向外，支持嵌套三元）。"""
    for _ in range(200):
        if "?" not in text:
            return text
        question = text.index("?")
        depth, colon = 0, question + 1
        while colon < len(text):
            if text[colon] == "(":
                depth += 1
            elif text[colon] == ")":
                if depth == 0:
                    break
                depth -= 1
            elif text[colon] == ":" and depth == 0:
                break
            colon += 1
        if colon >= len(text) or text[colon] != ":":
            raise ValueError("三元表达式缺少配对的 :")
        left_start, left_end = _operand_left(text, question)
        true_start, true_end = _operand_right(text, question)
        false_start, false_end = _operand_right(text, colon)
        condition = text[left_start:left_end + 1].strip()
        when_true = text[true_start:true_end + 1].strip()
        when_false = text[false_start:false_end + 1].strip()
        if not condition or not when_true or not when_false:
            raise ValueError("三元表达式有一侧为空")
        text = (text[:left_start] + f"if_else({condition},{when_true},{when_false})"
                + text[false_end + 1:])
    raise ValueError("三元表达式嵌套过深")


def fold_logical(text: str) -> str:
    """``a || b`` → ``max(a, b)``、``a && b`` → ``min(a, b)``。

    比较结果在本库是 1/0，取大/取小正好等价于「或/且」；非 0/1 操作数不应写这两个符号。
    """
    for _ in range(200):
        found = None
        for operator in ("||", "&&"):
            position = text.find(operator)
            if position >= 0 and (found is None or position < found[0]):
                found = (position, operator)
        if found is None:
            return text
        position, operator = found
        left_start, left_end = _operand_left(text, position)
        right_start, right_end = _operand_right(text, position + len(operator) - 1)
        function = "max" if operator == "||" else "min"
        text = (text[:left_start] + f"{function}({text[left_start:left_end + 1].strip()},"
                f"{text[right_start:right_end + 1].strip()})" + text[right_end + 1:])
    raise ValueError("逻辑运算符嵌套过深")


def to_canonical(text: str) -> tuple[str, list[str]]:
    """因子库公式列 → 本库规范写法。返回（转写文本，仍需处理的调用名）。"""
    normalized = strip_field_prefix(normalize_symbols(text or ""))
    normalized = normalize_fields(normalized)
    for translate in (fold_logical, replace_ternary):
        try:
            normalized = translate(normalized)
        except ValueError:
            # 三元/逻辑写法不完整就原样交给下游报错，别在这里吞掉
            pass
    expanded, unresolved = indicators.expand(normalized)
    renamed, unknown = rename_calls(expanded)
    return renamed, sorted(set(unknown) | set(unresolved))
