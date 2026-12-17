"""Non-executable formula interchange. Preserve unknown operations and arguments."""
import ast
import re

from .expr import window_argument

STAGES = {"没有公式": "mute", "等待数据": "warn", "可编译": "ok"}


def _tree(node):
    if isinstance(node, ast.Name):
        return {"name": node.id}
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, (ast.Tuple, ast.List)):
        return [_tree(item) for item in node.elts]
    if isinstance(node, (ast.BinOp, ast.UnaryOp)):
        operands = [node.left, node.right] if isinstance(node, ast.BinOp) else [node.operand]
        return {"op": type(node.op).__name__, "args": [_tree(x) for x in operands]}
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and all(k.arg for k in node.keywords):
        op = node.func.id
        args = [_tree(x) for x in node.args]
        i = window_argument(op)
        if 0 <= i < len(args) and isinstance(node.args[i], ast.Name):
            args[i] = {"parameter": node.args[i].id}
        return {"op": op, "args": args, "kwargs": {k.arg: _tree(k.value) for k in node.keywords}}
    raise ValueError('unrecognized structure')


def parse_tree(text):
    match = re.fullmatch(r'count\(dividend,\s*(\d+)y\)\s*/\s*(\d+)', text)
    if match:
        years, divisor = map(int, match.groups())
        return {"op": "Div", "args": [{"op": "count", "args": [{"name": "dividend"}, {"years": years}]}, divisor]}
    match = re.fullmatch(r'sum\(k=1\.\.(\d+),\s*w_k\s*\*\s*f_k\)', text)
    if match:
        return {"op": "sum", "index": "k", "start": 1, "end": int(match[1]),
                "body": {"op": "Mult", "args": [{"name": "w", "index": "k"}, {"name": "f", "index": "k"}]}}
    match = re.fullmatch(r'resid\(sentiment\s*~\s*(\d+)\s*个公司特征\)', text)
    if match:
        return {"op": "resid", "target": "sentiment", "features": "公司特征", "feature_count": int(match[1])}
    try:
        tree = _tree(ast.parse(text, mode="eval").body)
        return tree if isinstance(tree, dict) else None
    except (SyntaxError, ValueError, RecursionError):
        return None


def formula_record(record, result):
    has_files = result.compiled and all(result.files.get(f) for f in ('spec.json', 'factor.py', 'test_factor.py'))
    status = '没有公式' if not result.expression else ('可编译' if has_files else '等待数据')
    from .expr import clean
    text = clean(record.get("calc_expr") or result.expression)
    need = result.reason
    if status == '没有公式':
        need = '字典未填写计算表达式。请根据原文补录，已有的构造说明保留在左栏。'
    elif status == '可编译':
        need = ''
    elif 'llm_tag(' in text:
        need = '需提供研报标签的数值、对应行业和可用日期，再适配行业汇总。'
    elif 'dl_predict(' in text:
        need = '需提供对应模型的逐日或逐期预测分数及可用日期，或接入模型实现。'
    elif 'report=' in text:
        need = '需按报告期匹配上期值，并按披露日对齐；不能用前一交易日代替。'
    elif 'peers=' in text:
        need = '需提供逐公司、逐期的同行名单和选取规则，不能直接替换成行业分组。'
    elif 'factor_returns' in text:
        need = '需确认多因子收益序列及多元回归实现，不能用单一指数收益代替。'
    elif 'stddev(eps_est)' in text:
        need = '需同一预测期的分析师预测明细，按分析师计算均值与标准差，而非按交易日滚动。'
    elif 'stddev(surprise, n)' in text:
        need = '先核实 n 代表几个报告期，再接入历史盈利预测误差。'
    elif text.startswith('count(dividend,'):
        need = '需年度分红记录及同一年多次分红的计数规则，不用固定交易日近似。'
    elif text.startswith('sum(k='):
        need = '需各分项的定义、取值和权重规则，不默认等权。'
    elif text.startswith('resid(sentiment'):
        need = '需特征清单与回归设定，并区分解释部分和残差。'
    elif result.status == 'BLOCKED_OP':
        need = '需补充以下计算步骤的实现或对应输出：' + result.reason.removeprefix('未登记算子：')
    return {"factor_id": result.factor_id, "status": status, "original": record.get('calc_expr') or '',
            "tree": parse_tree(text) if text else None, "needed": need,
            "executable": result.expression if has_files else None,
            "inputs": result.required_fields, "missing_ops": result.missing_ops}
