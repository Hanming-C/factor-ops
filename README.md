# factor-ops —— A 股因子算子库

把「因子公式」变成「能算对的东西」：一套统一口径的算子 + 一个只认白名单的表达式引擎，
再加两件验证工具（字典覆盖率、与既有真值逐点对照）。不含任何授权行情数据。

- 当前版本 **0.1.0**，首版 8 个算子，字典 19 条表达式跑通。
- 算子口径写在 `registry/*.yaml`（唯一来源），代码只是实现。
- 算子库回答「算得对不对」；验证器回答「有没有用」——两件事分开验。

## 安装与运行

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

```python
from factor_ops import load_panel, evaluate

ctx = load_panel("csi300_ohlc.parquet", benchmark="csi300_index_daily.parquet")
vol = evaluate("ts_std(returns, 20) * sqrt(252)", ctx)
mom = evaluate("delay(close, 21) / delay(close, 252) - 1", ctx)
```

表达式只允许：四则运算、括号、一元负号、数值常量、字段名、登记函数。
不 eval 任意 Python；不认识的名字报 `E_UNKNOWN_OP` / `E_UNKNOWN_FIELD` / `E_BAD_PARAM` / `E_SYNTAX`。

## 三条钉死的口径

1. **分组**：`ts_*` 与 `delay` 按 code 分组、按 date 升序；`rank`/`zscore` 才按 date 分截面。禁止跨股票混窗。
2. **缺失**：窗口不足或窗口内缺值 → 缺失，不插值、不缩窗；停牌保留空行，`delay` 取到缺失也不跳过。
3. **方向**：算子只做数学，不翻转符号；方向由验证器按训练期 IC 决定。

## 首版算子（8 个，状态 tested）

`delay` `ts_mean` `ts_std`(ddof=0，可传 1) `ts_max` `abs` `sqrt` `log` `max`
另有 `delta` `ts_min` `ts_sum` 随实现附带；清单见 [docs/operators.md](docs/operators.md)。

## 目录

```
registry/            算子档案 YAML（口径唯一来源）+ 生成物 registry.json
src/factor_ops/      panel(契约/对齐) · time_ops · math_ops · expr(白名单求值) · fields · data
tests/               20 个单元测试（手算样本 + 隔离 + 乱序索引 + 边界 + 错误码）
tools/               build_registry · scan_dictionary · verify_against_truth · run_manifest
docs/                operators.md · coverage.md · validation_report.md · field_contract.md
examples/            一条命令跑通示例
```

## 验收数字（本地实测，可复现）

| 项目 | 结果 | 复现命令 |
|---|---|---|
| 单元测试 | 20 passed | `pytest -q` |
| 字典覆盖率 | 87 条中 19 条跑通（真实面板非空） | `tools/scan_dictionary.py` |
| 与既有真值逐点对照 | 5 条完全一致；2 条仅 0.3% 边界行偏差；期权口径问题 2 条；方向反转 1 条 | `tools/verify_against_truth.py` |

对照细目见 [docs/validation_report.md](docs/validation_report.md)。真值文件来自
`agentmatrix-research/data/factor_lab/factor_values/`，面板为沪深300 300 只 × 2019-01..2026-08。

## 已知问题（不掩盖，逐条待核）

1. **MOM_12_1 与真值互为倒数比值**：Spearman = −1.0，`truth = 1/(1+mine) − 1`。两个口径都「能跑」，
   必须拿原文/参照实现定谁是对的那个，本库暂不改实现去迎合真值。
2. **VOL_20 / VOL_60 与真值差 2.5% / 1.0%**：差值恰好等于 `ddof=1` 与 `ddof=0` 之比（20 窗 √(19/20)），
   本库默认 ddof=0 并显式记录；如需对齐旧真值，显式传 `ddof=1`，不静默改默认。
3. **约 6.3 万行的缺失位置错位**：真值在部分 (date, code) 上有值而我们为缺失，需核真值侧的预热/停牌处理。
4. **SIZE_FLOAT 不可算**：面板没有 `float_shares`，按契约报 `E_MISSING_FIELD`，不用近似值顶。
5. **回归算子未做**：`ols_slope` / `ols_resid` 属下一批，`BETA_252`、`IVOL_60_MKT` 因此被阻断。

## 下一步

1. 评审上面 5 条已知问题，定 `ddof`、`MOM_12_1` 口径与缺失对齐规则；
2. 补回归算子（含「同窗残差波动」与「逐日末端残差再滚动」两种口径的区分）；
3. 再扩截面算子（rank/zscore/neutralize）与 PIT 财务算子；
4. 之后才进入因子复现与验证器对接。
