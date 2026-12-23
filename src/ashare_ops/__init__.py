"""Standalone A-share operators. No compiler or validator imports."""
import ast
import inspect
import math
from copy import deepcopy

import pandas as pd

from .expr import CATALOG, FUNCTIONS, canonical, evaluate, analyze, ExprError
from .expr import clean, window_argument
from .panel import Context, ContractError

__version__ = '1.0.0'


def names():
    return tuple(sorted(CATALOG['operators']))


def catalog():
    return deepcopy(CATALOG)


def describe(name):
    return deepcopy(CATALOG['operators'][canonical(name)])


def resolve(name):
    return FUNCTIONS[name]


def compute(panel, expression):
    """Evaluate a registered formula; keep row order and original labels."""
    if not panel.columns.is_unique:
        raise ContractError('重复列名')
    data = panel.reset_index(drop=True)
    if not {'code', 'date'} <= set(data.columns) or data[['date','code']].isna().any().any():
        raise ContractError('需要非空 date、code')
    data['date'] = pd.to_datetime(data['date']).dt.normalize()
    data['code'] = data['code'].astype(str)
    if data['date'].isna().any() or data['code'].str.strip().eq('').any():
        raise ContractError('空主键')
    output = evaluate(expression, Context(data))
    output.index = panel.index
    return output


def make_factor(expression):
    """Bind validated DSL to the compute(panel) interface without executing source code."""
    info = analyze(expression)
    if info.error or info.unknown_fields or info.unknown_functions:
        raise ValueError(info.error or (info.unknown_fields + info.unknown_functions))
    tree = ast.parse(clean(expression), mode='eval')
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and not isinstance(node.op,(ast.Add, ast.Sub, ast.Mult, ast.Div)):
            raise ValueError('unsupported binary operator')
        if isinstance(node, ast.UnaryOp) and not isinstance(node.op, ast.USub):
            raise ValueError('unsupported unary operator')
        if isinstance(node, ast.Constant) and not math.isfinite(node.value):
            raise ValueError('non-finite constant')
        if isinstance(node, ast.Call):
            if node.keywords:
                raise ValueError('positional arguments only')
            name = canonical(node.func.id)
            try:
                inspect.signature(resolve(name)).bind(None, *node.args)
            except TypeError as exc:
                raise ValueError(f'{name}: {exc}') from exc
            pos = 1 if name in ('delay','delta') else window_argument(name)
            if 0 <= pos < len(node.args):
                arg = node.args[pos]
                if not isinstance(arg,ast.Constant) or type(arg.value) is not int or arg.value < (0 if name=='delay' else 1):
                    raise ValueError(f'{name}: invalid window')

    def factor(panel):
        return compute(panel, expression)
    return factor
