# A 股独立算子库 ashare-ops 1.0.0

无需安装 factor-ops 编译器或 AgentMatrix。Python ≥3.10，依赖 NumPy 和 pandas。已有完整 factor-ops 开发环境时直接使用内置的同一份源码，不要在同一环境重复安装两个发行包。

```bash
python3 -m pip install ./ashare_ops-1.0.0-py3-none-any.whl
```

从仓库根目录安装独立包可用 `python3 -m pip install ./src/ashare_ops`。不使用子模块和授权数据。

```python
import pandas as pd
import ashare_ops as ops

panel = pd.DataFrame({'date':pd.date_range('2024-01-01', periods=5),
                      'code':['A']*5, 'close':[1.,2.,3.,4.,10.]})
print(ops.names())
print(ops.describe('ts_mean'))
print(ops.compute(panel, 'ts_mean(close, 5)').iloc[-1])  # 4.0
print(ops.compute(panel, 'avg(close, 5)').iloc[-1])      # 5.5
```

## 技术指标展开

包内自带 51 个技术指标定义（`indicators.json`）。它们不是算子，而是「用现有算子怎么拼出这个指标」：

```python
from ashare_ops import indicators
print(indicators.names())                      # ATR / RSI / BOLL_UP ... 51 个
print(indicators.render("ATR", {"n": 10}))     # ts_mean(max(max(high - low, ...
```

外部平台写法按名字与位置参数绑定展开；参数字段含义不一致、或条目口径待确认（`needs_confirm`）都会报错，不硬算：

```python
indicators.expand("rank(ATR($close, $high, $low, 10)) / RSI($close, 6)")
```

## 在验证器中调用

在安装了独立包的环境，将下面两行放入提交目录的 factor.py，spec.json 声明 returns。此模式需要接收端预装本包，不是对原生编译器的替换。

```python
from ashare_ops import make_factor
compute = make_factor('ts_std_dev(returns, 20)')
```

`names()` 只计规范名；`catalog()` 返回档案副本，`describe(name)` 查签名、示例、分组、缺失值和版本。`resolve(name)` 返回底层函数，调用约定 `fn(Context(panel), series, ...)`。`compute(panel, expression)` 返回与输入同序的 Series。只接收已登记字段、数字、位置参数、四则运算和一元负号；不是任意 Python 或完整 BRAIN 语言。

## 数据与维护

- 使用 date、code 唯一的日频长表，交易日缺口须在输入端按口径保留，时间窗口按股票的观测行滚动，不自动填充。财务数据须预先按可见日对齐。时序与横截面排名不得互换。默认总体标准差；滚动协方差为样本口径。
- `ts_count` 数非空值；`max` 为逐元素上限比较；`ts_max` 为窗口最大值。`scale` 分母为零时有限输入返回零，缺失位置仍缺失。
- 维护时只改仓库 `registry/*.yaml` 和 `src/ashare_ops/` 对应实现，函数接入 `expr.py`；执行 `python3 tools/build_registry.py` 生成目录与包内注册表。别名从档案自动载入。扩展原生通道另做映射及独立逐点比对。
