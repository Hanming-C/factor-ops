"""Expand reviewed DSL definitions, never execute incoming code."""
import ast
import re
import inspect
import json
from .expr import FUNCTIONS, clean, canonical, window_argument


class Lower(ast.NodeTransformer):
    def __init__(self, defs):
        self.defs = defs
        self.stack = []
        self.missing = set()
        self.cost = 0

    def visit(self, node):
        self.cost += 1
        if self.cost > 4000:
            raise ValueError('展开超过节点上限')
        return super().visit(node)

    def visit_BinOp(self,node):
        if ast.unparse(node)=='stddev(eps_est) / max(abs(ts_mean(eps_est)), 1e-08)':
            return ast.parse('vector_std(eps_est) / max(abs(vector_mean(eps_est)), 1e-8)',mode='eval').body
        return self.generic_visit(node)

    def visit_Call(self, node):
        if not isinstance(node.func, ast.Name):
            raise ValueError('只允许直接调用')
        if ast.unparse(node)=='industry_median((cfo_ttm + rd_ttm) / ta, peers=25)':
            return ast.parse('peer_median25(peer_cash_profit_25)',mode='eval').body
        self.generic_visit(node)
        name = node.func.id
        if name == 'llm_tag' and not node.keywords and len(node.args)==2:
            x, tag = node.args
            if (isinstance(x,ast.Name) and x.id=='report_text' and isinstance(tag,ast.Constant)
                    and tag.value in ('capacity_cycle','demand_structure')):
                return ast.Name(id='text_'+tag.value,ctx=ast.Load())
        if name=='delay' and len(node.args)==1 and len(node.keywords)==1 and node.keywords[0].arg=='report':
            n = node.keywords[0].value
            x = node.args[0]
            if isinstance(n,ast.Constant) and type(n.value) is int and n.value==1:
                if ast.unparse(x)=='holders':
                    return ast.Name(id='holders_report_lag1',ctx=ast.Load())
                if ast.unparse(x)=='fund_hold_mv / free_float_cap':
                    return ast.parse('fund_hold_mv_report_lag1 / free_float_cap_report_lag1',mode='eval').body
        if name in ('delay','avg') and len(node.args)==2 and not node.keywords and isinstance(node.args[0],ast.Name):
            x,n = node.args[0].id,node.args[1]
            if isinstance(n,ast.Constant) and type(n.value) is int:
                if name=='delay' and (x,n.value) in {('rev_q',4),('np_q',4),('gp_q',4),('roe_q',4),('np_yoy',1)}:
                    return ast.Name(id=f'{x}_report_lag{n.value}',ctx=ast.Load())
                if name=='avg' and x in ('ta','equity') and n.value==2:
                    return ast.parse(f'({x}+{x}_period_start)/2',mode='eval').body
        if name=='ols_resid' and len(node.args)==3 and ast.unparse(node.args[1])=='factor_returns':
            name='multi_resid'
        if name in FUNCTIONS:
            if (name in ('delay','ts_delay','delta','ts_delta','avg') or window_argument(name)>=0) and name!='multi_resid':
                for arg in node.args[:1]:
                    if any(isinstance(f,ast.Name) and f.id in ('np_q','roe_q','gp_q','rev_q','np_yoy','holders','equity','ta') for f in ast.walk(arg)):
                        raise ValueError('报告期字段（report）不能默认按交易日滚动，请提供可比期口径')
            node.func.id = canonical(name)
            if not node.keywords:
                try:
                    inspect.signature(FUNCTIONS[name]).bind(None, *node.args)
                except TypeError as err:
                    raise ValueError(f'{name}() 窗口或参数不匹配：{err}') from err
                i = 1 if name in ('delay','delta') else window_argument(name)
                if 0 <= i < len(node.args) and not isinstance(node.args[i],ast.Name):
                    n = node.args[i]
                    if not isinstance(n, ast.Constant) or type(n.value) is not int or n.value < (0 if name=='delay' else 1):
                        raise ValueError(f'{name}() 窗口非法')
            return node
        if name not in self.defs:
            self.missing.add(name)
            return node
        if name in self.stack or len(self.stack) >= 16:
            raise ValueError('算子循环引用或嵌套过深：'+name)
        rule = self.defs[name]
        args = rule['args']
        if (not rule.get('source') or not isinstance(args,list) or not all(isinstance(k,str) and k.isidentifier() for k in args)
                or len(set(args)) != len(args) or len(args)!=len(node.args) or node.keywords):
            raise ValueError('扩展缺少依据或参数不符：'+name)
        values = dict(zip(args,node.args))
        body = ast.parse(rule['body'],mode='eval').body
        calls = {n.func for n in ast.walk(body) if isinstance(n,ast.Call)}
        used = {n.id for n in ast.walk(body) if isinstance(n,ast.Name) and n not in calls}
        if used != set(args):
            raise ValueError('扩展必须显式传入全部变量：'+name)
        class Substitute(ast.NodeTransformer):
            def visit_Name(self, n):
                return n if n in calls else values[n.id]
        self.stack.append(name)
        out = self.visit(Substitute().visit(body))
        self.stack.pop()
        return out


def lower(record):
    text = clean(str(record.get('calc_expr') or ''))
    if not text:
        # 新入库的因子往往只有 formula_expr（论文/平台原写法）
        text = str(record.get('formula_expr') or '')
    text = clean(text)
    # 只有本层认得的写法先用原始算子名换掉（换完就不再依赖 Sum/Count 这些平台名）
    text = re.sub(r'\bcount\(\s*dividend\s*,\s*3y\s*\)',
                  '(dividend_events_y0 + dividend_events_y1 + dividend_events_y2)',text)
    weighted = re.fullmatch(r'sum\(k=1\.\.(\d+),\s*w_k\s*\*\s*f_k\)',text)
    if weighted and 1 <= int(weighted[1]) <= 64:
        text = ' + '.join(f'w_{i} * f_{i}' for i in range(1,int(weighted[1])+1))
    # 再走通用写法转写：字段记号、指标调用、三元与逻辑写法。
    # 对本库自己的写法是幂等的；转写不了的留给缺口清单，不能当作“没有公式”一笔勾掉。
    from .library_input import to_canonical
    text, _ = to_canonical(text)
    text = clean(text)
    defs = record.get('operator_defs') or {}
    if isinstance(defs,str):
        defs = json.loads(defs)
    if not isinstance(defs,dict) or set(defs).intersection(FUNCTIONS):
        raise ValueError('扩展不能覆盖内置算子')
    try:
        tree = ast.parse(text, mode='eval')
    except SyntaxError:
        return text, sorted(set(re.findall(r'\b([A-Za-z_]\w*)\s*\(',text))-set(FUNCTIONS))
    visitor = Lower(defs)
    before = ast.dump(tree)
    out = visitor.visit(tree)
    if any(isinstance(n,ast.UnaryOp) and not isinstance(n.op,ast.USub) for n in ast.walk(out)):
        raise ValueError('只支持一元负号')
    return (text if before==ast.dump(out) else ast.unparse(out)), sorted(visitor.missing)
