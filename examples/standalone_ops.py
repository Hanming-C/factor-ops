"""Run all catalog examples with deterministic test inputs (not market data)."""
import numpy as np
import pandas as pd
import ashare_ops as ops

rng = np.random.default_rng(42)
dates = pd.bdate_range('2020-01-01', periods=320)
df = pd.DataFrame({'code': np.repeat(['A','B','C','D'],len(dates)),
                   'date': list(dates)*4, 'industry':np.repeat(['I','I','J','J'],len(dates))})
for name in ('open','close','returns','index_returns','volume','turn','amount','float_shares',
             'equity','np_ttm','np_yoy','target_price'):
    df[name] = rng.uniform(0.1, 2., len(df))
for field,size in [('factor_returns',3),('eps_est',4),('peer_cash_profit_25',25)]:
    df[field] = rng.normal(size=(len(df),size)).tolist()
for name in ops.names():
    expression = ops.describe(name)['example']
    values = ops.make_factor(expression)(df)
    assert values.index.equals(df.index) and np.isfinite(values).any(), name
    print(name,expression,int(values.notna().sum()))
print('OK:', len(ops.names()))
