import json
import numpy as np
import pandas as pd
import pytest
from factor_ops.target_agentmatrix import compile_record
from factor_ops.target_sync import sync


def rec(expr, **extra):
    return dict(factor_id='HM:CHECK', calc_expr=expr, **extra)


def compute(result, **cols):
    assert result.compiled, result.reason
    scope = {}
    exec(result.files['factor.py'], scope)
    return scope['compute'](pd.DataFrame(dict(date=pd.date_range('2020-01-01', periods=4), code='A', **cols)))


def test_new_operator_expands_and_runs():
    result = compile_record(rec('ts_delay(spread(close, open), 1)', operator_defs={
        'spread': {'args':['a','b'], 'body':'(a-b)/b', 'source':'unit test'}}))
    np.testing.assert_allclose(compute(result, close=[2,4,6,8], open=[1,1,1,1]), [np.nan,1,3,5],equal_nan=True)
    assert 'spread' in json.loads(result.files['spec.json'])['metadata']['original_expr']
    np.testing.assert_allclose(compute(compile_record(rec('count(close, 2)')),close=[1,np.nan,2,3]),[np.nan,1,1,2],equal_nan=True)


def test_operator_gap_and_recompile(tmp_path):
    row = rec('outer(close, inner(x=other(close)))')
    sync([row],out_dir=tmp_path,verify=False)
    gaps = json.loads((tmp_path/'operator_gaps.json').read_text())
    assert set(gaps)=={'outer','inner','other'}
    row = rec('twice(close)',operator_defs={'twice':{'args':['x'],'body':'x*2','source':'test'}})
    sync([row],out_dir=tmp_path,verify=False)
    row['operator_defs']['twice']['body']='x*3'
    assert sync([row],out_dir=tmp_path,verify=False).compiled
    row['operator_defs']['twice']['body']='twice(x)'
    assert not compile_record(row).compiled
    assert not compile_record(rec('ts_mean(close, 2, 3)')).compiled
    assert not compile_record(rec('delay(close, -1)')).compiled


def test_compile_before_data_and_report_axis():
    ratio = compile_record(rec('equity / cap'))
    np.testing.assert_allclose(compute(ratio,equity=[2]*4,cap=[4]*4),[.5]*4)
    with pytest.raises(KeyError):
        compute(ratio,cap=[4]*4)
    change = compile_record(rec('holders / delay(holders, report=1) - 1'))
    np.testing.assert_allclose(compute(change,holders=[10,10,20,20],holders_report_lag1=[5,5,10,10]),[1]*4)
    assert 'holders_report_lag1' in change.required_fields
    assert not compile_record(rec('ols_resid(returns, factor_returns, 2)')).compiled


def test_composition():
    r = compile_record(rec('sum(k=1..2, w_k * f_k)'))
    np.testing.assert_allclose(compute(r,w_1=[.2]*4,w_2=[.8]*4,f_1=[1]*4,f_2=[2]*4),[1.8]*4)
    r = compile_record(rec('industry_mean(llm_tag(report_text, "capacity_cycle"), industry)'))
    assert 'text_capacity_cycle' in r.required_fields
    assert not compile_record(rec('dl_predict(model=undisclosed)')).compiled


def test_group_code_and_special_windows():
    r = compile_record(rec('industry_mean(close, industry)'))
    np.testing.assert_allclose(compute(r,close=[1,2,3,4],industry=['X']*4),[1,2,3,4])
    div = compile_record(rec('count(dividend, 3y) / 3'))
    np.testing.assert_allclose(compute(div, **{f'dividend_events_y{i}':[v]*4 for i,v in enumerate([2,0,1])}),[1]*4)
    eps = compile_record(rec('stddev(eps_est) / max(abs(ts_mean(eps_est)), 1e-8)'))
    np.testing.assert_allclose(compute(eps,eps_est=[[1.,3.]]*4),[.5]*4)
    peer = compile_record(rec('(cfo_ttm + rd_ttm) / ta - industry_median((cfo_ttm + rd_ttm) / ta, peers=25)'))
    np.testing.assert_allclose(compute(peer,cfo_ttm=[10]*4,rd_ttm=[4]*4,ta=[1]*4,peer_cash_profit_25=[list(range(25))]*4),[2]*4)


def test_vector_ols_and_unknowns():
    res = compile_record(rec('ols_resid(returns, factor_returns, 4)'))
    xs = [[0,0],[0,1],[1,0],[1,1]]
    actual = compute(res,returns=[0,0,0,4],factor_returns=xs)
    np.testing.assert_allclose(actual, [np.nan,np.nan,np.nan,1],equal_nan=True)
    with pytest.raises(ValueError):
        compute(res,returns=[0,0,0,4],factor_returns=[1,2,3,4])
    # resid 已是已注册算子（Resid 别名），用一个确实未登记的名字检查缺口上报
    assert 'bar_resid' in compile_record(rec('bar_resid(close, 5)')).missing_ops
    # 统计记法没有写明具体因子，按「需显式化」上报，而不是笼统的语法错误
    notation = compile_record(rec('bar_resid(sentiment ~ 415 个公司特征)'))
    assert notation.status == 'BLOCKED_MODEL' and '待显式化' in notation.reason


def test_adapt_nested_and_invalid_future_inputs(tmp_path):
    assert compile_record(rec('rank(count(dividend,3y)/3)')).compiled
    assert compile_record(rec('rank(stddev(eps_est)/max(abs(ts_mean(eps_est)),1e-8))')).compiled
    assert not compile_record(rec('ts_mean(close, -3)')).compiled
    assert not compile_record(rec('ts_mean(np_q, 4)')).compiled
    assert not compile_record(rec('delay(np_q, 2)')).compiled
    assert not compile_record(rec('close / 0')).compiled
    rows=[rec('foo(bar(close))'),dict(factor_id='HM:OK',calc_expr='close / open')]
    sync(rows,out_dir=tmp_path,verify=False)
    gap=json.loads((tmp_path/'compile_gaps.json').read_text())
    assert len(gap)==1 and gap[0]['missing_ops']==['bar','foo']


def test_strict_cli(tmp_path):
    import subprocess, sys
    from pathlib import Path
    f = tmp_path/'input.csv'
    f.write_text('factor_id,calc_expr\nHM:X,spread(close)\nHM:EMPTY,\n')
    cmd = [sys.executable,str(Path(__file__).resolve().parents[1]/'tools/agentmatrix_sync.py'),'--dictionary',str(f),'--out',str(tmp_path/'run'),'--no-verify','--require-complete']
    first = subprocess.run(cmd, capture_output=True,text=True)
    assert first.returncode==1 and json.loads(first.stdout)['uncompiled_formulas']==1
    f.write_text('factor_id,calc_expr\nHM:X,close/open\nHM:EMPTY,\n')
    assert subprocess.run(cmd,capture_output=True).returncode==0


def test_registry_covers_runtime():
    from pathlib import Path
    from factor_ops.expr import FUNCTIONS, ALIASES
    data=json.loads((Path(__file__).resolve().parents[1]/'registry/registry.json').read_text())
    assert set(FUNCTIONS)==set(data['aliases'])
    for name, target in ALIASES.items():
        assert data['aliases'][name]==data['operators'][target]['id']


def test_parity_requires_common_values(tmp_path):
    from factor_ops.target_verify import check_parity
    from factor_ops.panel import Context
    panel=pd.DataFrame(dict(date=pd.date_range('2020-01-01',periods=2),code='A',close=[1,2]))
    result=compile_record(rec('ts_mean(close,20)'))
    (tmp_path/'factor.py').write_text(result.files['factor.py'])
    assert check_parity(tmp_path,result.expression,Context(panel))['status']!='passed'


def test_input_contract_and_compiler_slug():
    assert compile_record(dict(factor_id='HM:16项',calc_expr='close/open')).slug.isidentifier()
    assert not compile_record(rec('ts_mean(close,1) + 1e500')).compiled
