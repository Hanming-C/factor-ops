# factor-ops —— A 股因子算子库

把「因子公式」变成「能算对的东西」：一套统一口径的算子 + 一个只认白名单的表达式引擎，
再加两件验证工具（字典覆盖率、与既有真值逐点对照）。不含任何授权行情数据。

- 当前版本 **0.2.0**，登记 15 个算子，字典 21 条表达式跑通。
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

## 算子（15 个登记，状态 tested）

- **时序**：`delay` `ts_mean` `ts_std`(ddof=0，可传 1) `ts_max` `ts_median`（另附 `delta` `ts_min` `ts_sum`）
- **回归统计**：`ols_slope` `ols_resid`(pointwise 残差序列) `resid_std`(windowwise 窗内残差标准差) `correlation`
- **截面**：`rank` `zscore`（按交易日分组，与时序 `ts_rank` 严格区分）
- **数学**：`abs` `sqrt` `log` `max`

清单与签名见 [docs/operators.md](docs/operators.md)。

## 目录

```
registry/            算子档案 YAML（口径唯一来源）+ 生成物 registry.json
src/factor_ops/      panel(契约/对齐) · time_ops · math_ops · expr(白名单求值) · fields · data
tests/               31 个单元测试（手算样本 + lstsq 对照 + 隔离 + 乱序索引 + 边界 + 错误码）
tools/               build_registry · scan_dictionary · verify_against_truth · run_manifest
docs/                operators.md · coverage.md · validation_report.md · field_contract.md
examples/            一条命令跑通示例
```

## 验收数字（本地实测，可复现）

| 项目 | 结果 | 复现命令 |
|---|---|---|
| 单元测试 | 31 passed | `pytest -q` |
| 字典覆盖率 | 87 条中 21 条跑通（真实面板非空） | `tools/scan_dictionary.py` |
| 与既有真值逐点对照 | 9 条完全一致；3 条仅 0.3% 边界行偏差；2 条 ddof 差；2 条倒数口径；2 条待核 | `tools/verify_against_truth.py` |

对照细目见 [docs/validation_report.md](docs/validation_report.md)。真值文件来自
`agentmatrix-research/data/factor_lab/factor_values/`，面板为沪深300 300 只 × 2019-01..2026-08。

## 已知问题（不掩盖，逐条待核，结论见 docs/recommendations.md）

1. **MOM_12_1 / MOM_6_1 与真值互为倒数**：Spearman 均为 −1.000000，`truth = 1/(1+mine) − 1`。
   系统性约定差异，需定稿：改字典表达式，还是确认真值侧存错。
2. **IVOL_60_MKT 表达式字面口径 ≠ 真值**：字典写 `stddev(ols_resid(...),60)`，字面实现与真值 Spearman 0.9989、
   数值差最大 60%；改 `resid_std(...)` 后与真值 **100% 吻合**。建议改写字典表达式。
3. **VOL_20 / VOL_60 与真值差 2.5% / 1.0%**：比值中位数精确等于 √(19/20)、√(59/60)，即 ddof 口径差。
4. **约 6.2 万行缺失位置错位**：真值有值而我们缺失，需核真值侧预热/停牌处理（与算子无关，跨因子普遍存在）。
5. **SIZE_FLOAT / 财务类因子仍被阻断**：面板缺 `float_shares`、`np_ttm` 等字段，按契约报 `E_MISSING_FIELD`，不用近似值顶。

## 下一步

1. 按 [docs/recommendations.md](docs/recommendations.md) 定稿三处口径（IVOL、MOM 倒数、ddof），改字典表达式；
2. 补 PIT 财务字段（`np_ttm` `rev_ttm` `cfo_ttm` `equity` `ta` …）与 `avg` `industry_mean` `ts_rank`；
3. 接上验证器与因子值落盘（run manifest 已就绪）；
4. 之后进入因子复现与上游提交。
