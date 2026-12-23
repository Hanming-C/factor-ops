# factor-ops —— A 股因子算子库

[打开算子字典 ↗](https://hanming-c.github.io/factor-catalog/operators/) · [重建页面](docs/operator_dictionary.md)

**独立使用入口：** [ashare-ops 安装与调用](src/ashare_ops/README.md) · [算子、别名和示例](docs/operators.md) · [技术指标展开](docs/indicators.md) · [算子需求盘点](docs/operator_demand.md)。仅使用算子库时不需要初始化 AgentMatrix 子模块。

把「因子公式」变成「能算对的东西」：一套统一口径的算子 + 一个只认白名单的表达式引擎，
再加两件验证工具（字典覆盖率、与既有真值逐点对照）。不含任何授权行情数据。

- 当前版本 **1.3.0**。全自动流程见 [每周流水线](docs/weekly_pipeline.md)：一条命令跑完编译 → 目标验证 → 报告 → 上站点。编译器是验证前的公式读取与计算层；两条产物路径：自包含实现（[接入说明](docs/target_agentmatrix.md)）与**目标原生公式**（[native_target](docs/native_target.md)）。
- 原生路径把公式降级到目标验证器自己的公式词汇，产物 `compute(panel)` 直接调用目标的 `compile_formula`，因此"目标算子库看不懂"这件事由目标解析器当场判定，不由我们声明。上游版本锁在 `upstream/LOCK.json`。
- 算子口径写在 `registry/*.yaml`（唯一来源），代码只是实现。
- 算子库回答「算得对不对」；验证器回答「有没有用」——两件事分开验。

## 安装与运行

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

```bash
# 每周一条命令：字典 → 编译（自包含 + 原生）→ 目标验证 → 报告 → 上站点
python3 tools/weekly_pipeline.py            # 本地全跑
python3 tools/weekly_pipeline.py --publish  # 再发布到自己的仓库（不碰目标仓库）

# 公式 → 目标原生提交（解析 + 目标算子执行 + 逐点比对 + 目标验证器本体）
python3 tools/native_sync.py --out build/native_bundles
python3 tools/native_sync.py --compile-only --require-complete   # 有缺口即退出 1

# 目标还缺的算子：生成加法式补丁、逐点比对、补丁前后全量对照
python3 tools/build_operator_patch.py
python3 tools/operator_parity.py
python3 tools/verify_operator_patch.py --save reports/operator-patch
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

## 部分算子示例（完整目录见 docs/operators.md）

- **时序**：`delay` `delta` `ts_mean` `ts_std`(ddof=0，可传 1) `ts_max` `ts_min` `ts_sum` `ts_median` `ts_rank` `avg`(期初期末均值)
- **回归统计**：`ols_slope` `ols_resid`(pointwise 残差序列) `resid_std`(windowwise 窗内残差标准差) `correlation` `ts_count`
- **截面**：`rank` `zscore` `winsorize`（按交易日分组，与时序 `ts_rank`、组内 `group_rank` 严格区分）
- **分组**：`industry_mean` `industry_median` `neutralize` `group_rank`（按 (date, group) 双维分组）
- **数学**：`abs` `sqrt` `log` `max` `min` `sign`

清单与签名见 [docs/operators.md](docs/operators.md)。

## 目录

```
registry/            算子档案 YAML（口径唯一来源）+ 生成物 registry.json
src/factor_ops/      panel(契约/对齐) · time_ops · math_ops · expr(白名单求值) · fields · data
tests/               84 个单元测试（手算样本 + lstsq 对照 + 隔离 + 乱序索引 + 边界 + 错误码 + PIT 前视检查 + 编译产物）
tools/               build_registry · scan_dictionary · verify_against_truth · run_manifest
                     emit_submission（单条表达式→factor.py）· crosscheck_dialects（方言对拍）
                     compile_agentmatrix（批量编译提交目录）· verify_agentmatrix_bundles（七项验证）
                     agentmatrix_sync（新因子自动入库后的增量同步：编译+验证+状态+待办+报告+导出）
                     render_agentmatrix_view（把「原先写法 → 标准格式」渲染成一页对照视图）
docs/                operators.md · coverage.md · validation_report.md · field_contract.md
                     target_agentmatrix.md（提交目录契约、状态分类、实测结果）
examples/            一条命令跑通示例
```

## 验收数字（本地实测，可复现）

| 项目 | 结果 | 复现命令 |
|---|---|---|
| 单元测试 | 84 passed | `pytest -q` |
| 提交目录编译 | 87 条字典 → 21 条产物（15 条 demo 可执行 + 6 条缺 turn/index_returns） | `tools/compile_agentmatrix.py` |
| 提交目录验证 | spec 21/21 · 自包含 21/21 · 单测 21/21 · 真实面板一致性 21/21（diff=0、掩码 0 处不符） | `tools/verify_agentmatrix_bundles.py` |
| 增量同步 | 首次 `NEW 87`/21 产物；重跑 `UNCHANGED 87`/0 写出；改 1 条表达式 → `CHANGED 2`/写出 1 个 | `tools/agentmatrix_sync.py` |
| 字典覆盖率 | 87 条中 21 条跑通；65 条被阻断 | `tools/scan_dictionary.py` |
| 阻断诊断 | 25 条只差数据、7 条属模型流程、3 条定义不全、1 条窗口未绑定、25 条无表达式 | 同上 |
| 与既有真值逐点对照 | 9 条完全一致；3 条仅 0.3% 边界行偏差；2 条 ddof 差；2 条倒数口径；2 条待核 | `tools/verify_against_truth.py` |

对照细目见 [docs/validation_report.md](docs/validation_report.md)。真值文件来自
`agentmatrix-research/data/factor_lab/factor_values/`，面板为沪深300 300 只 × 2019-01..2026-08。

## 编译到 AgentMatrix 提交目录

对方只读一份东西：`submissions/<name>/` 下的 `factor.py`（`compute(panel)`）、`spec.json`、`test_factor.py`。
`spec.json` 的 `formula` 只是元数据，不参与计算；`required_fields` 会被拿去和面板列做集合比较，
所以派生字段必须落到底层列。

```bash
python3 tools/compile_agentmatrix.py \
    --dictionary ~/Desktop/factor-catalog/factor-db/data/dictionary.csv \
    --out build/agentmatrix_bundles

python3 tools/verify_agentmatrix_bundles.py --bundles build/agentmatrix_bundles \
    --teacher-repo ~/Desktop/agentmatrix-research \
    --panel ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_ohlc.parquet \
    --benchmark ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_index_daily.parquet
```

**以后字典持续进新因子时，只跑这一条**（增量、幂等、库侧补齐自动转产物、阻断自动进待办）：

```bash
python3 tools/agentmatrix_sync.py --dictionary ~/Desktop/factor-catalog/factor-db/data/dictionary.csv \
    --out build/agentmatrix_bundles --teacher-repo ~/Desktop/agentmatrix-research \
    --panel ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_ohlc.parquet \
    --benchmark ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_index_daily.parquet \
    --export build/submissions_ready
```

细则（读取规则、八类状态、逐因子结果、目标侧三个摩擦点）见 [docs/target_agentmatrix.md](docs/target_agentmatrix.md)。

## 财务与行业数据如何接入

```python
from factor_ops import load_panel, attach_pit_financials, attach_industry, evaluate

ctx = load_panel("panel.parquet", benchmark="index.parquet")
ctx = attach_pit_financials(ctx, statements, ["np_ttm", "equity", "ta"])   # 按公告日对齐
ctx = attach_industry(ctx, industry_map)                                   # code → 行业
ep = evaluate("np_ttm / cap", ctx)

momentum = "delay(close, 21) / delay(close, 252) - 1"
industry_neutral_momentum = evaluate("neutralize(" + momentum + ", industry)", ctx)
```

- **PIT 铁律**：`attach_pit_financials` 只按 `ann_date` 做 as-of 合并，公告日之前一律缺失；
  与报告期对齐会直接产生前视偏差（`tests/test_pit.py` 专门锁这条）。
- 行业字段缺失的行返回缺失，**不并入「其它」组**——并入会把不同行业的基准混成一个。
- 面板缺字段时报 `E_MISSING_FIELD` 并停下，不用近似值顶替（`SIZE_FLOAT` 目前就是这种情况）。

## 已知问题（不掩盖，逐条待核，结论见 docs/recommendations.md）

1. **MOM_12_1 / MOM_6_1 与真值互为倒数**：Spearman 均为 −1.000000，`truth = 1/(1+mine) − 1`。
   系统性约定差异，需定稿：改字典表达式，还是确认真值侧存错。
2. **IVOL_60_MKT 表达式字面口径 ≠ 真值**：字典写 `stddev(ols_resid(...),60)`，字面实现与真值 Spearman 0.9989、
   数值差最大 60%；改 `resid_std(...)` 后与真值 **100% 吻合**。建议改写字典表达式。
3. **VOL_20 / VOL_60 与真值差 2.5% / 1.0%**：比值中位数精确等于 √(19/20)、√(59/60)，即 ddof 口径差。
4. **约 6.2 万行缺失位置错位**：真值有值而我们缺失，需核真值侧预热/停牌处理（与算子无关，跨因子普遍存在）。
5. **25 条因子只差数据**：`float_shares`、`cap`、`np_ttm`、`equity`、`ta` 等字段尚未接入。算子侧已就绪（`attach_pit_financials` + 24 个算子），数据一到即可解锁。
6. **SUE 的窗口 `n`、EST_DISPERSION 的 `ts_mean(eps_est)` 没有绑定**：属定义不全，不是算子缺失。

## 下一步

1. 按 [docs/recommendations.md](docs/recommendations.md) 定稿三处口径（IVOL、MOM 倒数、ddof），改字典表达式；
2. **接数据**：财务报表（要 `report_period` + `ann_date` 两列）、股本与市值、行业分类——接上即解锁 25 条因子；
3. 定 SUE / EST_DISPERSION 的窗口与同行近邻口径（`peers=25` 需先定义相似度）；
4. 因子值落盘已具备条件（run manifest 含数据快照哈希、算子版本、ddof、价格基准）；
5. 验证器与因子复现按你的节奏排期（要开始时说一声，run manifest 与算子侧都已就位）。
