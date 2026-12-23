"""技术指标定义：用已登记算子写成的表达式，供展开与外部公式转写复用。

指标不是算子。这里保存的是「一个指标怎么用现有算子拼出来」，
以及它在各平台公式里的位置参数顺序（``signature``），
于是 ``ATR($close, $high, $low, 10)`` 这类外部写法能按名字和参数绑定成本库表达式。

两处硬约定：

* ``needs_confirm`` 为真的条目（口径待确认）**不参与自动展开**——宁可报缺口，不猜口径；
* 展开只做代换，不改变任何计算含义；算不出来的名字原样留下，由调用方进缺口清单。
"""
from __future__ import annotations

import json
import re
from importlib.resources import files

TABLE = json.loads(files(__package__).joinpath("indicators.json").read_text(encoding="utf-8"))
DEFINITIONS = {name: value for name, value in TABLE.items() if not name.startswith("_")}
BY_LOWER = {name.lower(): name for name in DEFINITIONS}

_CALL = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)\s*\(")


_OPS: set[str] | None = None


def known_operator(name: str) -> bool:
    """是不是已登记的算子（延迟导入，避免与 expr 互相 import）。"""
    global _OPS
    if _OPS is None:
        from .expr import FUNCTIONS

        _OPS = {key.lower() for key in FUNCTIONS}
    return name.lower() in _OPS


class IndicatorError(ValueError):
    """指标展开失败：名字不认识、参数个数或含义对不上。"""


def names() -> list[str]:
    return sorted(DEFINITIONS)


def definition(name: str) -> dict:
    key = resolve(name)
    return json.loads(json.dumps(DEFINITIONS[key]))


def resolve(name: str) -> str:
    if name in DEFINITIONS:
        return name
    lowered = name.lower()
    if lowered in BY_LOWER:
        return BY_LOWER[lowered]
    raise IndicatorError("未登记的技术指标：" + str(name))


def render(name: str, params: dict | None = None) -> str:
    """展开成一条可直接求值的表达式；params 覆盖档案里的默认值。"""
    entry = DEFINITIONS[resolve(name)]
    values = {**(entry.get("params") or {}), **(params or {})}
    text = entry["expr"]
    bounds = dict(entry.get("where") or {})
    for _ in range(8):
        changed = False
        for key in sorted(bounds, key=len, reverse=True):
            pattern = r"\b" + re.escape(key) + r"\b"
            if re.search(pattern, text):
                text = re.sub(pattern, "(" + bounds[key] + ")", text)
                changed = True
        if not changed:
            break
    else:
        raise IndicatorError("中间量代换没有收敛：" + name)
    try:
        return text.format(**values)
    except KeyError as error:
        raise IndicatorError(f"{name} 缺参数 {error.args[0]}（档案默认值：{entry.get('params')}）") from error


def _argument(token: str):
    token = token.strip()
    if token.startswith("$"):
        token = token[1:]
    if not token:
        raise IndicatorError("空参数")
    if re.fullmatch(r"-?\d+(\.\d+)?", token):
        number = float(token)
        return int(number) if number.is_integer() else number
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", token):
        return token.lower()
    raise IndicatorError("无法识别的参数：" + token)


def split_arguments(text: str) -> list[str]:
    """按顶层逗号切分参数（括号内的逗号不算）。"""
    parts, depth, current = [], 0, ""
    for character in text:
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
        if character == "," and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += character
    if current.strip():
        parts.append(current)
    return [part.strip() for part in parts]


def bind(name: str, arguments: list[str]) -> dict:
    """把外部调用的位置参数绑到档案参数上，并校验字段含义一致。"""
    key = resolve(name)
    entry = DEFINITIONS[key]
    if entry.get("needs_confirm"):
        raise IndicatorError(f"{key} 口径待确认，先不动")
    signature = entry.get("signature") or []
    if len(arguments) != len(signature):
        raise IndicatorError(f"{key} 需要 {len(signature)} 个参数（{signature}），收到 {len(arguments)} 个")
    params: dict[str, object] = {}
    for slot, raw in zip(signature, arguments):
        value = _argument(raw)
        if isinstance(value, str):
            if value != slot:
                raise IndicatorError(f"{key} 参数位 {slot} 收到字段 {value}，含义不一致")
            continue
        params[slot] = value
    for needed in re.findall(r"\{(\w+)\}", entry["expr"]):
        if needed not in {**entry.get("params", {}), **params}:
            raise IndicatorError(f"{key} 缺参数 {needed}")
    return params


def expand(text: str) -> tuple[str, list[str]]:
    """把文本里的外部指标调用换成本库表达式；返回（新文本，未处理的名字）。

    未处理包含两种情况：不认识的指标名，以及口径待确认的条目。
    """
    unresolved: list[str] = []
    out, index = [], 0
    for match in _CALL.finditer(text):
        raw = match.group(1)
        if match.start() < index:
            continue
        if raw.lower() not in BY_LOWER:
            if not known_operator(raw):
                unresolved.append(raw)
            continue
        start = match.end() - 1
        depth, position = 0, start
        while position < len(text):
            if text[position] == "(":
                depth += 1
            elif text[position] == ")":
                depth -= 1
                if depth == 0:
                    break
            position += 1
        if position >= len(text):
            break
        inner = text[start + 1:position]
        try:
            params = bind(raw, split_arguments(inner))
        except IndicatorError:
            unresolved.append(raw)
            out.append(text[index:position + 1])
            index = position + 1
            continue
        out.append(text[index:match.start()])
        out.append("(" + render(raw, params) + ")")
        index = position + 1
    out.append(text[index:])
    return "".join(out), sorted(set(unresolved))
