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

import ast
import keyword
import re
from typing import NamedTuple

from ashare_ops import indicators

from .expr import ALIASES, FUNCTIONS
from .fields import FIELD_CONTRACT

_SYMBOLS = {
    "×": "*", "·": "*", "÷": "/", "−": "-", "–": "-", "—": "-",
    "（": "(", "）": ")", "，": ",", "；": ";", "％": "%",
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
    "net_profit_yoy": "np_yoy", "profit_yoy": "np_yoy", "np_yoy_ttm": "np_yoy",
    "turnover_rate": "turn", "turn_d": "turn", "turnover_d": "turn",
    "ret_d": "returns", "return_d": "returns", "daily_turn": "turn",
}
_SYNONYM_TOKEN = re.compile(r"(?<![A-Za-z0-9_.])([a-z][a-z0-9_]{2,24})(?!\s*\()")

#: 平台把「派生量」直接写成一个字段名；这里按同族条目已用的窗口换算成表达式。
#: 1 月 = 21 交易日、3 月 = 63、6 月 = 126（字典里「1月波动率」等条目本身就是这么写的）。
_FIELD_EXPRESSIONS = {
    "ret_1m": "close / delay(close, 21) - 1",
    "ret_3m": "close / delay(close, 63) - 1",
    "ret_6m": "close / delay(close, 126) - 1",
    "volatility_1m": "ts_std(returns, 21) * sqrt(252)",
    "volatility_3m": "ts_std(returns, 63) * sqrt(252)",
    "volatility_6m": "ts_std(returns, 126) * sqrt(252)",
    "avg_amount_1m": "ts_mean(amount, 21)",
    "avg_turnover_21d": "ts_mean(turn, 21)",
    "avg_turnover_60d": "ts_mean(turn, 60)",
    "avg_turnover_252d": "ts_mean(turn, 252)",
    "up_move": "max(delta(close, 1), 0)",
    "down_move": "max(0 - delta(close, 1), 0)",
}
#: 名字里带窗口与倍数的平台字段（布林带一类）：``bollinger_upper_20_2`` → ``BOLL_UP(close, 20, 2)``
_PARAMETERIZED = re.compile(r"(?<![A-Za-z0-9_.])(bollinger_(?:upper|lower))_(\d+)_([\d.]+)(?![A-Za-z0-9_])")
_PARAMETERIZED_TARGET = {"bollinger_upper": "BOLL_UP", "bollinger_lower": "BOLL_DN"}

#: 平台写法 ``ADV20`` = 过去 20 日的日均成交额（WorldQuant 定义，落在 amount 上）
_ADV = re.compile(r"(?<![A-Za-z0-9_])(?:ADV|adv)(\d+)\b")
_INDCLASS = re.compile(r"IndClass\.([A-Za-z_][A-Za-z0-9_]*)")

_CALL = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)\s*\(")

#: 本库已登记名字 → 规范名。规范名优先，别名只在没有同名规范名时参与归一，
#: 否则 ``Rank`` 这类别名会把 ``rank`` 反写成大写，下游按规范名匹配的规则就全部失效。
_CANONICAL = {name.lower(): name for name in set(FUNCTIONS) - set(ALIASES)}
for _alias in ALIASES:
    # 别名一律归到它自己的小写写法（Slope → slope）；指向哪个规范算子由引擎的别名表决定。
    # 小写正好是 Python 关键字时（If → if）保留原拼写，否则会被解析器当成关键字直接报错。
    _lower = _alias.lower()
    _CANONICAL.setdefault(_lower, _alias if keyword.iskeyword(_lower) else _lower)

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


#: 中文/平台写法里常见「√252」「ln MktCap」这种不带括号的函数写法
_BARE_FUNCTION = re.compile(
    r"(?<![A-Za-z0-9_.])(sqrt|log)(?![A-Za-z0-9_.])\s*(-?[\d.]+|[A-Za-z_][A-Za-z0-9_.]*)")


def normalize_symbols(text: str) -> str:
    """把各家写法里的符号统一成 Python 运算符（``^`` 幂次由 replace_power 处理）。"""
    for source, target in _SYMBOLS.items():
        text = text.replace(source, target)
    # 根号：`√252` / `√(x)` 都要写成 sqrt(...)
    text = re.sub(r"√\s*\(", "sqrt(", text)
    text = re.sub(r"√\s*(-?[\d.]+|[A-Za-z_][A-Za-z0-9_.]*)", r"sqrt(\1)", text)
    text = re.sub(r"(?<![A-Za-z0-9_.])(?:ln|lg)(?![A-Za-z0-9_.])", "log", text)
    # 「√252」「ln market_cap」「log cap」这类不带括号的写法补成函数调用；
    # 名字后面直接跟标识符字符的（log_return）不动，避免把字段名切开
    text = _BARE_FUNCTION.sub(lambda match: f"{match.group(1)}({match.group(2)})", text)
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


#: 时间窗位置上的非整数一律取整：WorldQuant 公开公式的窗口是扰动量
#: （同一条公式里 delta 写 2.72412、delta 又写 1.4635），不取整就永远读不了。
#: 想保留原值不取整，把这里改成 False，窗口会照旧报「窗口非法」。
ROUND_FUZZY_WINDOWS = True


def _round_windows(tree: ast.AST) -> tuple[ast.AST, list[tuple[float, int]]]:
    """把「窗口参数位置上的非整数」取整；返回（改写后的树，[(原值, 取整后)…]）。"""
    from .expr import window_argument

    changes: list[tuple[float, int]] = []

    class Rounded(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            name = getattr(node.func, "id", None)
            # delay / delta 的第二个参数是滞后步长，同样只能是整数
            index = 1 if name in ("delay", "delta") else (window_argument(name) if name else -1)
            if index < 0 or index >= len(node.args):
                return node
            argument = node.args[index]
            if isinstance(argument, ast.Constant) and isinstance(argument.value, float) \
                    and not argument.value.is_integer():
                rounded = int(round(argument.value))
                if rounded < 1:
                    rounded = 1
                changes.append((argument.value, rounded))
                node.args[index] = ast.Constant(value=rounded)
            return node

    return Rounded().visit(tree), changes


def _apply_rank_window(text: str) -> str:
    """``Rank(x, 1)`` → 截面 ``rank(x)``；``Rank(x, n)`` → ``ts_rank(x, n)``。

    判据（来源原文已逐条核对）：国泰君安《数量化专题93》表 6 里，截面排名写作单参数 ``RANK(x)``，
    时序排名写作 ``TSRANK(x, n)``；Qlib 的 ``Rank(feature, N)`` 是时序滚动排名。
    本库两者分开，所以第二个参数是 1 时按截面处理、≥2 时按时序处理。改口径只需改这个函数。
    """
    from .expr import canonical

    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError:
        return text
    changed = False

    class Ranked(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            name = getattr(node.func, "id", None)
            if canonical(name or "") != "rank" or len(node.args) != 2:
                return node
            window = node.args[1]
            if not (isinstance(window, ast.Constant) and isinstance(window.value, int)):
                return node
            nonlocal changed
            changed = True
            if window.value <= 1:
                node.args = node.args[:1]
                return node
            return ast.Call(func=ast.Name(id="ts_rank", ctx=ast.Load()), args=node.args, keywords=[])

    result = Ranked().visit(tree)
    return ast.unparse(ast.fix_missing_locations(result)) if changed else text


#: 中文写法里能一对一映射的部分：字段名与「N 日平均换手率」这类固定说法
_CJK_FIELDS = {
    "成交量": "volume", "成交额": "amount", "换手率": "turn", "流通股本": "float_shares",
    "流通市值": "cap", "收盘价": "close", "最高价": "high", "最低价": "low", "开盘价": "open",
    "收益率": "returns", "净利润": "np_ttm", "总资产": "ta", "净资产": "equity",
}
_CJK_MEAN = re.compile(r"(?:过去\s*)?(\d+)\s*(?:个(?:市场)?交易日|天|日)\s*(?:的)?"
                       r"(?:平均换手率|换手率的算术平均值|turn\s*的算术平均值)")
_PROSE_TAIL = re.compile(r"(?:，|,|；|;|。|\s+where\s+|\s+that\s+|\s*\()\s*"
                         r"(?:反映|其中|表示|说明|composite|where|即|，)")


def normalize_chinese(text: str) -> str:
    """中文写法里可一对一映射的部分：字段名、``N 日平均换手率``、尾部的说明文字。

    只做能一对一对应的替换；整句方法描述（如「按月调整基数暴露」）不猜，由编译器归为「非公式」。
    """
    # 先去尾部的说明从句（必须在替换之前：替换出来的 ts_mean(turn, 5) 自带逗号，
    # 之后再按逗号切就会把表达式本身切掉）
    text = re.split(r"[，；。]", text)[0]
    if "(" not in text:
        text = re.split(r"[,;]", text)[0]
    # 再吃掉「N 日平均换手率」这种固定说法，最后换字段名（否则换手率先变成 turn，说法就对不上了）
    text = _CJK_MEAN.sub(lambda match: f"ts_mean(turn, {match.group(1)})", text)
    for chinese, field in sorted(_CJK_FIELDS.items(), key=lambda kv: -len(kv[0])):
        text = text.replace(chinese, field)
    # 去掉「因子名 = 」这种赋值写法
    # 「因子名 = 」前缀：等号后面不能再跟一个等号，否则 `close == open` 会被吃掉变成 `= open`
    text = re.sub(r"^\s*[A-Za-z_\u4e00-\u9fff]{2,24}\s*=(?!=)\s*", "", text)
    # 去掉尾部的说明从句与括号注释，只保留表达式本体
    if "（" not in text and "(" not in text:
        text = re.split(r"[，；。]", text)[0]
    match = re.search(r"\s+where\s+|\s*\((?:composite|含|其中)", text)
    if match:
        text = text[:match.start()]
    return text.strip()


def normalize_percent(text: str) -> str:
    """``5%`` → ``(5/100)``。

    本库的 turn / returns 一律小数口径，所以中文写法里的「× 100%」折成 ``×(100/100)=1``，
    正好落在小数口径上——不是把 100 丢了。直接删百分号会差两个数量级。
    """
    return re.sub(r"(\d+(?:\.\d+)?)\s*[%％]", r"(\1/100)", text)


#: 平台把期间写成 1M / 12M：按交易日换算（1 月 = 21 天，1 年 = 252 天）
_PERIOD_UNITS = {"M": 21, "Y": 252, "D": 1}


def normalize_periods(text: str) -> str:
    """把 ``12M`` / ``24M`` / ``1Y`` / ``5D`` 这类期间写法换成交易日数（1 月 = 21 天，1 年 = 252 天）。

    只在窗口参数位置（前面是逗号或左括号、后面是右括号或逗号）替换，别动 ``MA20`` 那种名字。
    """
    def replace(match: re.Match[str]) -> str:
        number, unit = int(match.group(1)), match.group(2).upper()
        return str(number * _PERIOD_UNITS[unit])

    return re.sub(r"(?<=[, (])\s*(\d+)\s*([MYD])\s*(?=[),])", replace, text)


def looks_like_prose(text: str) -> bool:
    """整句方法描述（不是公式）的判据：**转写之后**仍含中文、且没有可解析的函数调用结构。

    判据放在转写之后，是因为「换手率 = 成交量 / 流通股本」这类中文公式转写得出可执行表达式；
    只有转写完还剩整句中文描述的，才是「非公式」。只影响分类与文案，不改任何计算。
    """
    if not text or not re.search(r"[\u4e00-\u9fff]", text):
        return False
    return not re.search(r"[A-Za-z_][A-Za-z0-9_]*\s*\([^()]*\)", text)


def numbers(text: str) -> list[str]:
    """文本里的数字字面量（用于「数字账」：改动前后必须能一一解释）。"""
    return re.findall(r"(?<![A-Za-z0-9_.])(\d+(?:\.\d+)?)", text)


def calls(text: str) -> list[str]:
    """文本里的调用名（用于「算子账」）。"""
    return [function for function in re.findall(r"([A-Za-z_][A-Za-z0-9_]*)\s*\(", text)]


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

    text = _PARAMETERIZED.sub(
        lambda match: f"{_PARAMETERIZED_TARGET[match.group(1)]}(close, {match.group(2)}, {match.group(3)})",
        text)
    for name, expression in _FIELD_EXPRESSIONS.items():
        pattern = r"(?<![A-Za-z0-9_.])" + re.escape(name) + r"(?![A-Za-z0-9_(])"
        text = re.sub(pattern, "(" + expression + ")", text)
    # 平台把字段当函数写：Amount() 就是成交额字段
    text = re.sub(r"(?<![A-Za-z0-9_.])Amount\s*\(\s*\)", "amount", text)
    text = _ADV.sub(lambda match: f"ts_mean(amount, {match.group(1)})", text)
    text = _INDCLASS.sub(r"\1", text)
    text = _FIELD_TOKEN.sub(replace_field, text)
    # 小写同义写法只在「后面不是括号」时替换，避免动到算子名
    return _SYNONYM_TOKEN.sub(
        lambda match: _FIELD_SYNONYMS.get(match.group(1).lower(), match.group(1)), text)


#: 平台把四则运算写成函数：``Mul(a, b)`` / ``Div(a, b)`` / ``Sub(a, b)`` / ``Add(a, b)``
_ELEMENTARY_CALLS = {"mul": "*", "multiply": "*", "div": "/", "divide": "/",
                     "sub": "-", "subtract": "-", "add": "+", "plus": "+"}
_ELEMENTARY_NODES = {symbol: node for symbol, node in
                     (("*", ast.Mult), ("/", ast.Div), ("-", ast.Sub), ("+", ast.Add))}


def rewrite_elementary_calls(text: str) -> str:
    """``Mul(a, b)`` 这类函数写法 → ``a * b``；解析不了就原样返回，交给下游报错。"""
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError:
        return text
    changed = False

    class Rewritten(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            symbol = _ELEMENTARY_CALLS.get((getattr(node.func, "id", "") or "").lower())
            if not symbol or len(node.args) != 2 or node.keywords:
                return node
            nonlocal changed
            changed = True
            return ast.BinOp(left=node.args[0], op=_ELEMENTARY_NODES[symbol](), right=node.args[1])

    result = Rewritten().visit(tree)
    return ast.unparse(ast.fix_missing_locations(result)) if changed else text


def replace_power(text: str) -> str:
    """``a ^ b`` → ``pow(a, b)``：WorldQuant 用 ``^`` 表示幂次，本库用函数写法。"""
    for _ in range(200):
        caret = text.find("^")
        if caret < 0:
            return text
        left_start, left_end = _operand_left(text, caret)
        right_start, right_end = _operand_right(text, caret)
        base = text[left_start:left_end + 1].strip()
        exponent = text[right_start:right_end + 1].strip()
        if not base or not exponent:
            raise ValueError("幂次写法不完整")
        text = (text[:left_start] + f"pow({base},{exponent})" + text[right_end + 1:])
    raise ValueError("幂次写法嵌套过深")


def _match_open(text: str, close: int) -> int:
    """``close`` 处 ``)`` 对应的 ``(`` 下标。"""
    depth = 0
    position = close
    while position >= 0:
        if text[position] == ")":
            depth += 1
        elif text[position] == "(":
            depth -= 1
            if depth == 0:
                return position
        position -= 1
    raise ValueError("括号不配对")


def _name_start(text: str, end: int) -> int:
    """``end`` 往前取标识符起点（``foo.bar`` 这类点号一起收）。"""
    start = end
    while start >= 0 and (text[start].isalnum() or text[start] in "._"):
        start -= 1
    return start + 1


def _operand_left(text: str, index: int) -> tuple[int, int]:
    """取 ``index`` 左边那个操作数的区间（括号组 / 函数调用 / 裸标识符）。

    注意 ``((rank(x))^y)``：``^`` 左边是 ``rank(x)``，而不是 ``(rank(x))``——
    紧贴括号左边还有标识符时，整个 ``name(...)`` 才是一个操作数。
    """
    position = index - 1
    while position >= 0 and text[position].isspace():
        position -= 1
    if position < 0:
        raise ValueError("缺少左操作数")
    if text[position] == ")":
        start = _match_open(text, position)
        name_end = start - 1
        if name_end >= 0 and (text[name_end].isalnum() or text[name_end] in "._"):
            start = _name_start(text, name_end)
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


def _condition_span(text: str, question: int) -> tuple[int, int]:
    """``c ? a : b`` 里条件 c 的区间。

    两种常见写法都要认：条件带括号（``((a > b) ? x : y)``）——取那个括号组；
    条件不带括号（``a > b ? x : y``）——从 ``?`` 一路往左扫到同层的 ``(`` 或 ``,``，
    整段都算条件。只取最后一个词会把 ``a >`` 留在外面，译出 ``a > if_else(b, x, y)``。
    """
    position = question - 1
    while position >= 0 and text[position].isspace():
        position -= 1
    if position >= 0 and text[position] == ")":
        return _operand_left(text, question)
    start = position
    depth = 0
    while start >= 0:
        char = text[start]
        if char == ")":
            depth += 1
        elif char == "(":
            if depth == 0:
                break
            depth -= 1
        elif char == "," and depth == 0:
            break
        elif char == "?" and depth == 0:
            break
        start -= 1
    return start + 1, position


def _branch_end(text: str, start: int) -> int:
    """从 start 起找到「真/假分支」的结束位置（不含）：同层右括号或文本末尾，嵌套三元一起收进来。"""
    depth = 0
    end = start
    while end < len(text):
        char = text[end]
        if char == "(":
            depth += 1
        elif char == ")":
            if depth == 0:
                return end
            depth -= 1
        end += 1
    return len(text)


def replace_ternary(text: str) -> str:
    """``cond ? a : b`` → ``if_else(a 侧条件, a, b)``，逐层展开、支持嵌套。

    三个操作数都按「同层边界」取，不按「一个词」取：
    条件从 ``?`` 往左扫到分号/括号/起点，真分支是 ``?`` 与 ``:`` 之间整段，
    假分支从 ``:`` 起到同层右括号为止——所以 ``del ? high - low : 0`` 这种
    带四则的真分支、``x ? y : z ? p : q`` 这种右侧嵌套都能正确展开。
    """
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
        condition_start, _ = _condition_span(text, question)
        condition = text[condition_start:question].strip()
        when_true = text[question + 1:colon].strip()
        false_start = colon + 1
        false_end = _branch_end(text, false_start)
        when_false = text[false_start:false_end].strip()
        if not condition or not when_true or not when_false:
            raise ValueError("三元表达式有一侧为空")
        text = (text[:condition_start] + f"if_else({condition},{when_true},{when_false})"
                + text[false_end:])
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


#: 每步转写在报告里叫什么（审计与交付文档都用这张表）
STEP_LABELS = {
    "notation": "符号与 $ 前缀归一",
    "percent": "百分号 n% → (n/100)",
    "chinese": "中文写法（字段名 / N 日平均换手率 / 尾部说明从句）",
    "period": "期间单位换算（M→21 天，Y→252 天，D→1 天）",
    "fields": "平台字段归一（大写字段名 / ADVn / IndClass.x / 同义名）",
    "power": "幂号 a^b → pow(a,b)",
    "logical": "逻辑写法 || / && → max / min",
    "ternary": "三元 a?b:c → if_else(a,b,c)",
    "arithmetic": "四则运算的函数写法 → 运算符",
    "rank_window": "Rank(x,1)→截面、Rank(x,n≥2)→时序",
    "indicator": "技术指标展开成基础算子组合",
    "window_round": "模糊小数窗口取整",
    "alias": "别名与大小写归一",
}


class Translation(NamedTuple):
    """一次转写的结果：文本 + 仍需处理的调用名 + 逐步改动记录。"""

    text: str
    unresolved: list[str]
    steps: list[dict]


def _step(rule: str, before: str, after: str) -> dict:
    return {
        "rule": rule,
        "label": STEP_LABELS.get(rule, rule),
        "numbers": sorted(set(numbers(before)) - set(numbers(after))),
        "numbers_added": sorted(set(numbers(after)) - set(numbers(before))),
        "calls_added": sorted(set(calls(after)) - set(calls(before))),
        "calls_removed": sorted(set(calls(before)) - set(calls(after))),
    }


def translate(text: str) -> Translation:
    """公式列 → 本库规范写法，**并逐条记录每一步改了什么**。

    审计与交付文档都靠这份记录：哪条规则动过、动了哪个数字、加了哪个算子。
    只报结果不报过程的转写，事后没人能证明「译出来的意思没变」。
    """
    steps: list[dict] = []
    current = text or ""

    def run(rule: str, function) -> None:
        nonlocal current
        before = current
        try:
            after = function(before)
        except ValueError:
            return                      # 写法不完整就原样留给下游报错，不在这里吞
        if after != before:
            steps.append(_step(rule, before, after))
            current = after

    run("notation", lambda value: strip_field_prefix(normalize_symbols(value)))
    run("percent", normalize_percent)
    run("chinese", normalize_chinese)
    run("period", normalize_periods)
    run("fields", normalize_fields)
    run("power", replace_power)                     # 幂号要先于三元/逻辑：右操作数可能是括号组
    run("logical", fold_logical)
    run("ternary", replace_ternary)
    run("arithmetic", rewrite_elementary_calls)
    before = current
    current = _apply_rank_window(current)
    if current != before:
        steps.append(_step("rank_window", before, current))
    before = current
    expanded, unresolved = indicators.expand(current)
    if expanded != before:
        steps.append(_step("indicator", before, expanded))
    current = expanded
    if ROUND_FUZZY_WINDOWS:
        try:
            tree = ast.parse(current, mode="eval")
        except SyntaxError:
            pass
        else:
            tree, changes = _round_windows(tree)
            if changes:
                before = current
                current = ast.unparse(ast.fix_missing_locations(tree))
                steps.append(_step("window_round", before, current))
    before = current
    renamed, unknown = rename_calls(current)
    if renamed != before:
        steps.append(_step("alias", before, renamed))
    return Translation(renamed, sorted(set(unknown) | set(unresolved)), steps)


def to_canonical(text: str) -> tuple[str, list[str]]:
    """转写文本与仍需处理的调用名（保持旧签名；要改动记录用 translate()）。"""
    result = translate(text)
    return result.text, result.unresolved
