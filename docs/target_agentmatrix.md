# 编译到 AgentMatrix 提交目录（目标适配层）

本文件说明 `factor_ops.target_agentmatrix` 与两个工具：把本库表达式编译成目标仓库
`submissions/<name>/` 的三文件契约，并按**对方的读取方式**逐项验证。

**范围**：只做「格式适配 + 计算保真」。判定信号有没有用（IC/ICIR/成本/样本外）不在这里，
也不调用对方任何会改仓库的流程。

## 0.9.0 现行入口（下文历史统计不作当前覆盖率）

```bash
python3 tools/agentmatrix_sync.py --dictionary dictionary.csv --out build/check --no-verify --require-complete
```

只检查编译，不开验证器。每条公式保留 `metadata.original_expr` 与 `metadata.calc_expr`；调用 `factor.py` 的 `compute(panel)`，面板键为 date、code。缺输入时报错，不用模拟值补生产数据。`test_factor.py` 中的确定性数字仅测试程序。检查 `compile_gaps.json`（所有未编译表达式）和 `operator_gaps.json`（未实现调用到受影响因子的映射）。严格模式有缺口就退出 1；不阻止字典收录。普通增量同步也会重新检查，旧结果不作为本轮成功依据。

已有算子的组合可通过字典可选列 `operator_defs`（JSON）声明，例如 `{"spread":{"args":["a","b"],"body":"(a-b)/b","source":"定义出处"}}`。调用 `spread(close,open)` 展开为对应算术树。只允许可信、已核对定义；不接受任意 Python。新算法需要实现引擎和独立代码生成两条路径并补测试，不自动推测定义。

- `*_report_lag1/4` 和 `*_period_start` 必须提供当时可见的可比报告期值、计量期初值；不能用前一交易日替代。`dividend_events_y0…y2` 为近三个已实施年度现金分红事件次数。
- `eps_est` 为同公司同预测期的分析师数值向量，总体标准差。`factor_returns` 为稳定顺序多因子向量，含截距，满窗回归取当日残差；不接受标量指数替代。
- `peer_cash_profit_25` 由上游按原文名单提供 25 家同行现金盈利比值；`text_*` 接数值标签，不实现大模型抽取；`w_i`、`f_i` 逐项传入，不代选权重。
- 原始口径仍需复核。能生成文件不表示预测模型已训练、字段已接通、因子有效或通过远端 CI。

## 一、目标端到底怎么读（取自对方仓库，只读引用）

| 证据文件 | 读取规则 |
|---|---|
| `submissions/README.md` | 一个因子一个目录，**必须有** `factor.py`、`spec.json`、`test_factor.py` |
| `scripts/ci_factor_validate.py` | 读 `spec.json` 的 `factor_name` 与 `required_fields`；`set(required_fields) <= set(panel.columns)` 不满足即 `field_mapping_match failed` |
| 同上 | 现造 demo 面板：**60 个交易日 × 8 只股票，seed=42，只有 date/code/open/high/low/close/volume/amount** |
| 同上 | `importlib` 载入 `factor.py` 后调用 `compute(panel)`，结果按 `panel.index` 拼进因子帧 |
| `contracts/factor_research.py` | `spec.json` 的字段集合是 `FactorResearchSpec` 的 18 个字段 |
| 对方 CI 调用方式 | 按文件跑 pytest：`pytest <dir>/test_factor.py`（同目录同名文件会 import mismatch） |

三条硬约束因此成立：

1. `required_fields` 只能写**面板里真实存在的底层列**——派生字段（`returns`、`vwap`）必须落到 `close`、`amount`+`volume`；
2. `factor.py` 必须自包含，只依赖 `numpy` / `pandas` / `math`，**不得反向 import factor_ops**；
3. `test_factor.py` 必须能单文件跑通。

## 二、编译流程

```text
字典行（factor_id + calc_expr + 名称/定义/来源）
        ↓ analyze：算子是否登记、字段是否登记、窗口是否常量
        ↓ generate：拿到真实用到的字段与分组键
        ↓ panel_fields：标准字段 → 面板底层列（派生字段落到底层列）
        ↓ 判 demo 可用性：required_fields ⊆ demo 列 ?
        ↓ 生成三文件：factor.py（RUNTIME + to_python）/ spec.json / test_factor.py
        ↓ 生成期算黄金值（参照引擎在确定性面板上的首末有效点）
```

`spec.json` 除对方必填项外，把我们自己的可追溯信息放进 `metadata`：`origin_factor_id`、`calc_expr`、
`windows`、`functions`、`source_fields`、生成器版本。`formula` 字段写人可读公式（给评审看），
**不承担计算**——对方也只把它当元数据。

## 三、编译结果分类（互斥，逐条留原因）

| 状态 | 含义 | 处理 |
|---|---|---|
| `COMPILED` | 三文件齐备，且能在对方 demo 面板上算出值 | 可直接作为提交候选 |
| `COMPILED_DEMO_BLOCKED` | 三文件齐备，但依赖 demo 面板没有的字段（如 `turnover_rate`、`index_returns`） | 提交前需对方补数据或改声明 |
| `BLOCKED_EMPTY` | 字典没有计算表达式 | 回填表达式后再编译 |
| `BLOCKED_SYNTAX` | 不是单因子表达式（赋值、模型调用、非法运算符） | 归入模型/流程型，不进算子库 |
| `BLOCKED_OP` | 含未登记算子（`dl_predict`、`sde_vol`、`fde_*` 等） | 需先登记算子 |
| `BLOCKED_FIELD` | 含未登记字段 | 先补字段登记与口径 |
| `BLOCKED_WINDOW` | 滚动窗口不是常量（如 `nu`/`n` 未定） | 回原文确认，不猜窗口 |
| `BLOCKED_DATA` | 字段已登记但本库与目标面板都没有数据 | 补数据源，不伪造字段 |

## 四、本次实测（本库 87 条字典，真实面板 536,302 行）

编译：

| 结果 | 条数 |
|---|---|
| COMPILED（demo 可执行） | 15 |
| COMPILED_DEMO_BLOCKED（缺 turn / index_returns） | 6 |
| BLOCKED_DATA | 23 |
| BLOCKED_EMPTY | 25 |
| BLOCKED_OP | 7 |
| BLOCKED_SYNTAX | 5 |
| BLOCKED_FIELD | 3 |
| BLOCKED_WINDOW | 3 |
| **合计** | **87** |

验证（21 个产物，七项检查）：

| 检查 | 结果 |
|---|---|
| `spec_schema`（能被 `FactorResearchSpec` 构造，无未知键） | 21/21 passed |
| `isolation`（imports 仅 `__future__/math/numpy/pandas`） | 21/21 passed |
| `unit_tests`（逐文件 pytest） | 21/21 passed（各 7 用例 + 黄金值 subtests） |
| `parity`（真实面板 vs 引擎：主键、缺失掩码、数值） | 21/21 passed，`max_abs_diff = 0.0`，`mask_mismatch = 0` |
| `demo_panel`（对方 60×8 OHLCV 面板） | 10 passed；5 insufficient_history；6 failed（缺字段） |
| `target_ci`（直接调对方 `validate_submission`） | 15 条 `target_error`（对方缺 `summarize_factor_frame`）；6 条 `failed`（field_mapping_match） |

逐因子：

| 目录 | 因子 ID | demo 面板 | 单元测试 | 数值一致性（有效点） |
|---|---|---|---|---|
| amihud_20 | HM:AMIHUD_20 | passed（320 点） | passed | 0.0（530,302） |
| amplitude_20 | HM:AMPLITUDE_20 | passed（320） | passed | 0.0（530,302） |
| beta_252 | HM:BETA_252 | failed（缺 index_returns） | passed | 0.0（460,702） |
| intraday_rev_20 | HM:INTRADAY_REV_20 | passed（328） | passed | 0.0（530,602） |
| ivol_60_mkt | HM:IVOL_60_MKT | failed（缺 index_returns） | passed | 0.0（500,602） |
| kplus_20 | HM:KPLUS_20 | passed（320） | passed | 0.0（530,302） |
| maxret_20 | HM:MAXRET_20 | passed（320） | passed | 0.0（530,302） |
| mom_12_1 | HM:MOM_12_1 | insufficient_history | passed | 0.0（460,702） |
| mom_24_1 | HM:长期动量 MOM_24_1 | insufficient_history | passed | 0.0（385,102） |
| mom_6_1 | HM:MOM_6_1 | insufficient_history | passed | 0.0（498,502） |
| nret_20 | HM:NRET_20 | passed（320） | passed | 0.0（530,302） |
| pead_21 | HM:PEAD_21 | failed（缺 index_returns） | passed | 0.0（530,002） |
| plus_20 | HM:PLUS_20 | passed（320） | passed | 0.0（530,302） |
| rev_1m | HM:REV_1M | passed（312） | passed | 0.0（530,002） |
| rev_3m | HM:REV_3M | insufficient_history | passed | 0.0（517,402） |
| shadow_ratio_20 | HM:SHADOW_RATIO_20 | passed（328） | passed | 0.0（530,602） |
| turnover_20 | HM:TURNOVER_20 | failed（缺 turnover_rate） | passed | 0.0（526,756） |
| turnover_change | HM:TURNOVER_CHANGE | failed（缺 turnover_rate） | passed | 0.0（457,852） |
| turnover_vol_60 | HM:TURNOVER_VOL_60 | failed（缺 turnover_rate） | passed | 0.0（514,876） |
| vol_20 | HM:VOL_20 | passed（320） | passed | 0.0（530,302） |
| vol_60 | HM:VOL_60 | insufficient_history | passed | 0.0（518,302） |

`insufficient_history` 的含义是：对方 demo 面板只有 60 个交易日，窗口 ≥ 60 的因子整段落在预热期，
**这不是实现错误**——在真实面板上这些因子有效点分别是 38.5 万–51.8 万行。

## 五、目标侧三个摩擦点（不改对方代码，只记录）

1. **`summarize_factor_frame` 缺失**：`scripts/ci_factor_validate.py` 里
   `from research_core.factor_lab.evaluation import compute_forward_returns, summarize_factor_frame`
   在当前仓库状态下抛 `ImportError`，导致其自身 CI 脚本在该步中断。我们的验证器因此单独跑
   「demo 面板执行」与「真实面板一致性」，不依赖这段代码是否修好。
2. **demo 面板只有 60 个交易日**：252/504 日窗口的因子永远拿不到有效点，CI 会误判为
   `coverage_ratio = 0`。建议对方把 demo 面板扩到 ≥ 320 个交易日（我们的确定性测试面板就是 320 天）。
3. **demo 面板没有 `turnover_rate` / `index_returns`**：换手率与基准相关因子（本库 6 条）无法在
   demo 上验证；若要覆盖，需对方在 demo 面板里加这两列，否则只能按 `COMPILED_DEMO_BLOCKED` 交付。

## 六、命令

```bash
# 1) 批量编译（只写自己的 build 目录）
python3 tools/compile_agentmatrix.py \
    --dictionary ~/Desktop/factor-catalog/factor-db/data/dictionary.csv \
    --out build/agentmatrix_bundles

# 2) 按对方读取方式验证（只读对方仓库）
python3 tools/verify_agentmatrix_bundles.py \
    --bundles build/agentmatrix_bundles \
    --teacher-repo ~/Desktop/agentmatrix-research \
    --panel ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_ohlc.parquet \
    --benchmark ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_index_daily.parquet
```

产物：`build/agentmatrix_bundles/<slug>/{factor.py,spec.json,test_factor.py,manifest.json}`、
`compile_report.{json,csv}`、`verify_report.json`。`build/` 已在 `.gitignore` 里，不入库。

## 八、新因子自动入库之后：增量同步

以后字典里还会有更多带公式的因子进来（人工收的、自动抓研报提的、复现通过的）。
这一环不需要人盯：**跑一条命令**。

```bash
python3 tools/agentmatrix_sync.py \
    --dictionary ~/Desktop/factor-catalog/factor-db/data/dictionary.csv \
    --out build/agentmatrix_bundles \
    --teacher-repo ~/Desktop/agentmatrix-research \
    --panel ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_ohlc.parquet \
    --benchmark ~/Desktop/agentmatrix-research/data/factor_lab/panel_ohlc/csi300_index_daily.parquet \
    --export build/submissions_ready
```

### 什么时候跑

**每周一 10:00**（周频）。因子收取本身是周频：周一 09:00 高校论文、09:30 券商研报，10:00 在两者落库之后跑，
一次覆盖当周新增。平时随时可以手动跑同一条命令，跑多少次都幂等。

### 它按什么判「要不要重做」

每个因子有一条**记录指纹**（factor_id + 计算表达式 + 名称/定义/来源等关键元数据）写进
`build/agentmatrix_bundles/_state.json`。同步时逐个比对：

| 动作 | 触发条件 | 系统做什么 |
|---|---|---|
| `NEW` | 状态里没有这个 ID | 编译三文件 → 验证 → 记首次发现时间 |
| `CHANGED` | 指纹变了（公式或元数据改了） | 重编、重验，历史追加一条事件 |
| `UNCHANGED` | 指纹一致且有产物 | 什么都不写（幂等，第二次跑 0 产物） |
| `REBUILD` | 指纹一致但产物缺失 | 按状态文件重建，不重算语义 |
| `RETIRED` | 字典里已删除 | 标 RETIRED，**产物与目录名保留**，不静默删除、不允许别人复用该目录 |

### 库侧条件补齐也会自动转产物

阻断项每轮都会重新判定一次（只解析、不算数），所以**不需要改字典**：
今天因为缺算子/缺数据被挡下的因子，等算子登记好、数据接进来之后，下一次同步会自动
发现「它现在能编了」，直接写产物——这条在测试里锁死（`test_library_side_upgrade_turns_blocked_into_bundle`）。

### 阻断项自动归类成待办单

`out/todo/`：`operators.md`（缺算子）、`fields.md`（未登记字段）、`data.md`（字段已登记但数据源没有）、
`definitions.md`（窗口/参数/表达式不全）、`duplicates.md`（同一表达式多个 ID，只报告不自动合并）。
每张单子带条数、示例表达式与受影响因子，补齐后重跑自动流转。

### 其他自动落下的东西

- `_state.json`：每个因子的首次发现、最近编译/验证、指纹、产物哈希、状态变更历史、以及最近 20 次运行的记录；
- `submission_index.csv`：全量明细（目录、状态、demo 可用性、需字段、是否 READY）；
- `reports/sync_YYYY-MM-DD.md`：本次动作、验证结果、待办条数；
- `--export`：把 READY 的产物复制成干净的 `submissions/<slug>/{factor.py,spec.json,test_factor.py}` 树，供以后 fork 后直接开 PR。

### 实测（本库 87 条字典 + 模拟未来入库）

| 场景 | 结果 |
|---|---|
| 首次全量（87 条） | `NEW 87`，写出 21 个产物，待办：算子 7 / 字段 3 / 数据 23 / 定义 33 |
| 同一字典再跑一次 | `UNCHANGED 87`，写出 0 个，产物哈希不变（幂等） |
| 字典追加 5 条（4 新 + 1 条改公式） | `NEW 91`（新目录 23 个），重复检测命中 2 组 |
| 再跑同一份 | `UNCHANGED 91`，写出 0 |
| 只改 1 条表达式 + 1 条从缺字段变窗口未绑定 | `CHANGED 2`，写出 1 个（只有它需要重写），待办随之流动 |
| 两个 ID 撞同一目录名 | 先到的占 `vol_20`，后到的 `vol_20_ad83c6`，稳定不复用 |

## 八 · 续　一页对照视图（原先什么样 / 出了编译器是什么样）

```bash
python3 tools/render_agentmatrix_view.py \
    --dictionary ~/Desktop/quant_research/site/factor-db/data/dictionary.csv \
    --bundles build/agentmatrix_bundles \
    --out build/agentmatrix_bundles/view.html
```

一页自包含 HTML（无外部资源，可离线发给别人），每个因子一张可展开卡片，左中右三栏：

| 栏 | 内容 |
|---|---|
| ① 我们库里原来的样子 | 一行计算表达式 + 中文定义 + 来源 |
| ② 编译器做的事 | 字段落底表（`returns → close`、`turn → turnover_rate`、`vwap → amount + volume`…）、参数展开（`windows` / `ddof=0` / 满窗）、目标契约、demo 面板可用性判定、阻断原因与**待办归属** |
| ③ 对方读到的样子 | `spec.json` 节选 + `factor.py` 里 `compute(panel)` 的实际代码 + 七项验证 chips（含 parity 的比对点数与最大差） |

对照页只显示三种状态，按钮、卡片、分布条和 JSON 共用同一判断：

- **没有公式**：未填 `calc_expr`，文字构造说明仍保留。
- **等待数据**：已有表达式但未生成完整三文件。除了面板字段，还可能需要模型输出、参数确认或计算实现，见每条的 `needed`。
- **可编译**：已生成 `factor.py`、`spec.json`、`test_factor.py`。不表示通过目标 CI 或因子有效。

下载全部公式记录（JSON）保留原式 `original`、公式树 `tree` 和因子 ID。树是供程序读取的结构，不执行代码；未识别的结构保留原文并返回空树。底层诊断只用于排查，不作为页面分类。

## 九、边界

- 不改对方仓库任何文件；不向其写分支、不推提交。上传与否由用户决定。
- 同步只在自己的 `--out` 目录里写；`build/` 在 `.gitignore` 内。
- 不生成"看起来能跑"的近似实现：缺字段、缺算子、窗口未绑定一律阻断，并给出具体原因。
- 一致性判据是**全量主键 + 缺失掩码 + 数值**，不是相关系数，也不是"能跑就算过"。