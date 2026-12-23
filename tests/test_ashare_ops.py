import json
from pathlib import Path
import pandas as pd
import numpy as np
import pytest


def test_public_contract():
    import ashare_ops as ops
    from factor_ops import expr
    registry = json.loads((Path(__file__).parents[1]/'registry/registry.json').read_text())
    assert set(ops.names()) == set(registry['operators'])
    assert ops.catalog() == registry
    assert ops.FUNCTIONS is expr.FUNCTIONS
    assert ops.resolve('ts_std_dev') is expr.FUNCTIONS['ts_std']
    assert ops.describe('group_mean')['name'] == 'industry_mean'
    with pytest.raises(KeyError):
        ops.resolve('undefined_function')
    with pytest.raises(ValueError):
        ops.compute(pd.DataFrame({'date':[1], 'code':['A']}), 'close.shift(1)')


def frame():
    return pd.DataFrame(dict(code=['A','B','A','B','A','B'],date=pd.to_datetime(['2024-01-03','2024-01-02','2024-01-01','2024-01-03','2024-01-02','2024-01-01']),close=[4.,20.,1.,40.,2.,10.],open=[8.,40.,2.,80.,4.,20.]), index=[8,3,2,1,6,9])


@pytest.mark.parametrize('expr,last', [('covariance(close,open,3)',14/3),('ts_product(close,3)',8),('decay_linear(close,3)',17/6)])
def test_order_and_single_stock(expr,last):
    from ashare_ops import compute
    df = frame()
    for x in [df,df[df.code=='A']]:
        out = compute(x,expr)
        assert out.index.equals(x.index)
        assert out.loc[8] == pytest.approx(last)
        assert out.loc[[2,6]].isna().all()
        assert compute(x.assign(close=x.close.mask(x.index==6)),expr).loc[8] != last
    with pytest.raises(ValueError):
        compute(df,expr.replace(',3)',',2.5)'))


def test_scale_zero_and_missing():
    from ashare_ops import compute
    df = frame().assign(close=[0.,-3.,np.nan,0.,1.,np.nan])
    np.testing.assert_allclose(compute(df,'scale(close)'), [0,-.75,np.nan,0,.25,np.nan],equal_nan=True)
    with pytest.raises(ValueError):
        compute(df,'ts_delta(close,-1)')


def test_all_operators():
    import ashare_ops as ops
    rng=np.random.default_rng(124)
    df=pd.DataFrame({'code':np.repeat(['A','B','C'],12),'date':list(pd.date_range('2022-01-01',periods=12))*3,
                     'open':rng.uniform(1,4,36),'close':rng.uniform(1,4,36),'industry':['I']*36,
                     'factor_returns':rng.normal(size=(36,2)).tolist(),'eps_est':rng.normal(size=(36,3)).tolist(),
                     'peer_cash_profit_25':rng.normal(size=(36,25)).tolist()})
    for name in ops.names():
        args='close'
        if name in ('ols_slope','ols_resid','resid_std','correlation','covariance','ols_rsquare'): args='close,open,5'
        elif name=='sma': args='close,5,2'
        elif name=='ts_quantile': args='close,5,0.2'
        elif name=='pow': args='close,2'
        elif name in ('greater','less'): args='open,close'
        elif name=='if_else': args='close,open,close'
        elif name=='multi_resid': args='close,factor_returns,5'
        elif name in ('min','max'): args='open,close'
        elif name=='signed_power': args='close,0.5'
        elif name.startswith('vector_'): args='eps_est'
        elif name=='peer_median25': args='peer_cash_profit_25'
        elif name.startswith('ts_') or name in ('delay','delta','avg','decay_linear','ema'): args='close,5'
        elif name in ('group_rank','industry_mean','industry_median','neutralize'): args='close,industry'
        expr=f'{name}({args})'
        out=ops.compute(df,expr)
        assert out.notna().any(),expr
        shuffled=df.sample(frac=1, random_state=9)
        pd.testing.assert_series_equal(out,ops.compute(shuffled,expr).reindex(df.index),check_names=False)
        past=df[df.date < '2022-01-09']
        pd.testing.assert_series_equal(out.loc[past.index],ops.compute(past,expr),check_names=False)
        for alias in ops.describe(name).get('aliases',[]):
            assert ops.resolve(alias) is ops.resolve(name)


@pytest.mark.parametrize('expr',['scale(close)','decay_linear(close,3)','product(close,3)','ts_covariance(close,open,3)'])
def test_three_paths(expr):
    import ashare_ops as ops
    from factor_ops.codegen import RUNTIME, to_python
    df=frame()
    scope={}
    exec(RUNTIME+'\n'+to_python(expr),scope)
    np.testing.assert_allclose(scope['compute'](df),ops.compute(df,expr),equal_nan=True)


def test_validator_entry(tmp_path):
    from ashare_ops import make_factor
    from factor_ops.native_verify import run_upstream_validator
    from factor_ops import upstream
    assert upstream.commit() == upstream.lock()['commit']
    expression='ts_std_dev(returns, 20)'
    (tmp_path/'factor.py').write_text('from ashare_ops import make_factor\ncompute = make_factor('+repr(expression)+')')
    (tmp_path/'spec.json').write_text(json.dumps(dict(factor_name='vol20', library='custom',version='1',required_fields=['returns'])))
    result=run_upstream_validator(tmp_path)
    assert result['status']=='passed' and result['evaluation']['non_null_count']>0, result
    with pytest.raises(ValueError):
        make_factor('ts_mean(close, -5)')
    with pytest.raises(ValueError):
        make_factor('mystery(close)')


def test_catalog_examples_compile():
    import ashare_ops as ops
    for name in ops.names():
        spec=ops.describe(name)
        assert (Path(__file__).parents[1]/spec['tests']).is_file(),name
        ops.make_factor(spec['example'])
