# 变更记录

## 2026-12-23　指标展开接入编译链路

- 指标定义随包发布：`src/ashare_ops/indicators.json`（51 个指标 + 位置参数签名），
  API 在 `ashare_ops.indicators`（`render` / `bind` / `expand`）；口径待确认的条目拒绝自动展开。
- `library_input.to_canonical` 新增两层转写：去掉平台字段的 `$` 前缀、按名字与位置参数展开平台指标调用
  （`ATR($close,$high,$low,10)` → 本库表达式）。
- `codegen` 补齐 15 个新算子的自包含生成与比较语法，生成代码与引擎逐点一致（含 `ts_argmax` 位置口径）。
- 新增 `tools/compile_coverage.py`：整本字典跑一遍编译，统计拿到表达式与卡点归类。

## 2026-12-23　技术指标展开（第二批）

- 新增算子 `ts_mad`（平均绝对偏差 / AVEDEV）与 `cum_sum`（按股票累计求和），共 **52** 个算子。
- 新增 `indicators/indicators.json`：50 个技术指标（ATR、RSI、CCI、BOLL、TRIX、VR、ADX 家族、
  OBV、VPT、WVAD、WR、PSY、Bias、Aroon、Keltner、唐安奇通道等）全部用已登记算子写成表达式。
- 新增 `tools/indicator_expand.py` → `reports/indicator_expansion.json` + `docs/indicators.md`：
  逐个展开、在合成面板上真跑，并与字典缺口清单对照（字典 51 个指标名，已铺开 50 个）。

## 2026-12-23　算子扩容到 50 个

按因子库公式的真实调用补充算子：`pow`、`signed_power`、`ema`、`sma`、`ts_quantile`、
`ts_argmax`、`ts_argmin`、`ols_rsquare`、`ts_var`、`ts_skew`、`ts_kurt`、`greater`、
`less`、`if_else`，并登记 WorldQuant / 通达信写法的大小写别名（`Ref`、`Mean`、`Rank`、
`IdxMax`、`CsRank`、`SignedPower` 等），函数名解析改为大小写不敏感。
新增 `tools/demand_scan.py` 盘点因子库公式里的算子需求，输出 `docs/operator_demand.md`。

## 独立发行 ashare-ops 1.0.0

算子、字段、面板和表达式运行时移入 `src/ashare_ops/`，原导入路径只转发。36 个规范算子、13 个别名；新增滚动连乘的上游注册补丁与乱序回归测试。原版 AgentMatrix 不依赖此包。

## 1.3.0 — 算子缺口不许搁置

`tools/weekly_pipeline.py` 现在每周跑两遍真实链路：**基线上游**一遍、「基线上游 + 我们的算子补丁」
再一遍（补丁套在上游的临时拷贝上，子模块始终干净），并据此把算子缺口分成三类写进
`reports/native/operator_gap_worklist.{md,json}`：补丁已盖住 / **还需要补的** / 需要研究侧给口径的。
只要出现「还需要补的」，流水线**以非零退出**并把清单（算子、涉及因子、表达式、字典里的原文定义与出处）
交给周任务去实现——缺算子就补算子，不停在"报告里提一句"。

同时补上 `avg`（期初期末均值）的降级：`((x + (x - DELTA(x, n-1))) / 2)`——此前它被错映射成
`MEAN`，语义不同，属真错误，已修并加测试。测试 152 → **156**。

## 1.2.0 — 每周流水线（全自动）

新增 `tools/weekly_pipeline.py`：一条命令跑完「字典 → 自包含编译 + 原生编译 → 目标算子执行与逐点比对
→ 目标验证器 → 重新生成对照页 → 快照留档 → 发布自己的两个仓库」，任一阶段失败会打印卡在哪一段并以非零退出。
状态文件记录每条因子指纹，摘要首行直接给出**本周新增/变更/移除**。定时任务排在每周一 10:00（抓取任务之后），
抓取没完成也照跑并如实反映字典状态。

自动化的边界是刻意的：向目标仓库提交、补算子的数学定义、口径分歧裁定、模型类记录都不自动，
只列出并说明。测试 145 → **151**。

## 1.1.0 — 把缺的算子补上（加法式补丁 + 逐点比对）

新增 `integrations/agentmatrix/operators_ext.py`：15 个目标词汇表还没有的算子，按上游风格实现，
语义对齐本库已登记口径（满窗、ddof=0、缺失即缺失）。`tools/build_operator_patch.py` 自动生成
**只增不改**的补丁（`git apply --check` 自检 + 15 项真调用探测），`tools/operator_parity.py`
把新算子与本地引擎逐点比对（15/15 通过，最大相对差 2.3e-09），`tools/verify_operator_patch.py`
给出补丁前后全量对照。编译器的词汇表现在按**能力探测**工作：上游没打补丁就老实报缺口
（缺的名字用目标侧的算子名），绝不假装支持。

实测：进目标词汇 43 → **53**（62 条有公式），过目标验证器 17 → **20**，缺的算子只剩
`dl_predict`、`sde_vol`、`expected_component`、`fama_macbeth`、`map_to_equity` 五个模型/映射类。
测试 140 → **145**。

## 1.0.0 — 原生目标路径：产物直接跑在目标算子库上

上游 `AgentMatrixLab/agentmatrix-research` 以只读子模块锁定到 `64c063a`（Apache-2.0，见 `upstream/LOCK.json`）。
新增 `factor_ops.native`：把规范表达式降级到目标公式词汇（`MEAN/STD/SUM/MAX/MIN/DELTA/TS_RANK/RANK/CORR/REGBETA/LOG/ABS/SIGN`，
`delay` 用 `x - DELTA(x,d)` 恒等展开，`sqrt` 用幂运算），当场用目标 `compile_formula` 解析验证；无法表达的算子报缺口不改语义。
新增 `factor_ops.native_verify`：目标 demo 面板（320×8，seed 42）上执行、与本地引擎逐点比对（区分数值差异与有效点位置差异）、
并直接调用上游 `scripts/ci_factor_validate.validate_submission` 取得它自己的 checks 与评估指标。
新增 `tools/native_sync.py`：字典 → 原生提交三文件 + `native_report.json` + `native_gaps.json`，`--require-complete` 严格模式。
实测（87 条字典）：62 条有公式，43 条（69.4%）进入目标词汇并生成产物，其中 17 条通过目标验证器全链路，24 条等真实基本面列。
测试 111 → **139**。

## 0.9.0 — 公式编译与运行分离

支持带来源的算子展开、报告期历史列、年度事件计数、向量统计、多元回归、指定同行与显式加权合成。修正分组键代码生成、别名与未命中算子统计。`--no-verify --require-complete` 检查全部有公式记录，存在缺口时非零退出。此前的待办分组清零不代表算子已实现。

## 0.8.2 — 顶部筛选按钮也改用行业口径（修「算子未注册 (7)」）

上一版只换了卡片标签，漏了顶部筛选按钮——按钮仍按内部状态码显示，于是页面上还能看到「算子未注册 (7)」，
和卡片上写的「模型/文本输出·应离线落成字段」自相矛盾。现在：按钮与卡片同源（都取"页面上显示的口径"），
筛选按显示标签走；内部状态码不再对外出现。加了护栏测试：按钮标签必须 ⊆ 卡片标签，且不得出现内部状态码措辞。
测试 98 → **99**。

## 0.8.1 — 清掉「未注册字段/算子」这一类

按行业做法处理掉最后两条「未注册字段」，然后把这一整类清零：

- **`factor_returns` 正式登记进字段契约**（`fields.py`）：口径写明「多因子收益序列（市场/规模/价值），须声明是哪一套因子及其构造」，禁用「用单一指数收益冒充多因子」。登记后 `IVOL_60` 从「未注册字段」变成 **缺数据**（面板没有该列）——这是它的真实状态
- **窗口写成名字 = 定义不全，不是字段写错**：新增 `window_placeholders()`，`stddev(surprise, n)` 的 `n` 归到「定义不全·窗口需显式」（Qlib/BRAIN 同样不接受隐含窗口），`SUE` 因此从「字段」类转入定义类
- **别名表 `ALIASES`**（行业做法：算子名各家不同，登记别名即可互认）：`count` → `ts_count`（Qlib `Count(x,d)` / Alpha101 `sum(cond,d)`）、`stddev` → `ts_std`；算子档案里补 `aliases:` 字段；别名与规范算子共用同一实现，配不变量测试
- 效果：**`未注册字段` 2 → 0，`未注册算子` 0**；`fields.md` 清零，数据单 23 → 24，定义单 30 → 31
- 测试 94 → **98**

## 0.8.0 — 八期：阻断项改用行业口径分类（不再自创说法）

过去把读不了的写法一律叫「写法不符合表达式语法」，听起来像"我们库写错了"。对照 Qlib / WorldQuant BRAIN / Alpha101 的实际处置后改成行业口径：

- 新增 `factor_ops.notation`：把读不了的写法归到行业类别——`记法差异·可转写` / `未注册算子`（Qlib 官方术语 ExpressionSyntaxError + 注册自定义算子）/ `未注册字段·需提供该字段` / `模型/文本输出·应离线落成字段` / `复合因子·权重需显式` / `非闭式表达式·需注册算子或落字段` / `定义不全·窗口或分组需显式`
- 每条给出**行业标准写法**（如 `delay(x, report=1)` → 点时字段 `$$field` + `delay`，或注册 `delay_q`；`count(x,3y)` → `ts_sum(cond, 756)`）
- 待办单重组：新增 `todo/offline_fields.md`、`todo/notation.md`、`todo/custom_ops.md`；**`operators.md` 从 7 条降到 0 条**——模型类因子本来就不该算"缺算子"
- 对照页把行业口径当标签，内部状态码退为次级标注；页面不再出现自创性质判断词
- 测试 86 → **94**

## 0.7.0 — 七期：编译结果的对照视图（一页自动生成）

回答「原先什么样 / 出了编译器是什么样」：一页自包含 HTML，左中右三栏对照，随状态文件自动刷新。

- 新增 `factor_ops.target_view` + `tools/render_agentmatrix_view.py`：读字典 + `_state.json`，输出 `build/agentmatrix_bundles/view.html`
- 左栏原式（我们库里的写法）· 中栏编译器做的事（字段落底 `returns → close`、参数 `windows/ddof`、目标契约、判定与待办归属）· 右栏对方读到的产物（`spec.json` 节选 + `factor.py` 的 `compute(panel)` 节选）+ 七项验证 chips
- 支持按状态筛选（可编译 / 各阻断类）、搜索因子 ID·名称·表达式、一键展开收起；页面无外部依赖，可离线发给别人
- 设计原则：**自动生成、不手工精修**——数据只来自字典与状态文件，避免页面与产物脱节
- 测试 80 → **84**；文档更新 `docs/target_agentmatrix.md`

## 0.6.0 — 六期：新增因子自动入库后的增量同步

字典以后还会持续进新因子（人工收的、研报抓的、复现过的），这一环不再需要人盯。

- 新增 `factor_ops.target_verify`：把七项验证抽成模块，同步与独立验证工具共用一份判据
  （新增第 7 项 `manifest` 哈希校验，防止产物被手工改过没重编译）
- 新增 `factor_ops.target_sync` + `tools/agentmatrix_sync.py`：一条命令完成
  「增量编译 → 验证 → 状态 → 待办 → 报告 → 导出」
- 增量按**记录指纹**（factor_id + 表达式 + 关键元数据）判 `NEW/CHANGED/UNCHANGED/REBUILD/RETIRED`；
  第二次跑 0 产物（幂等）；字典删掉的标 RETIRED，产物与目录名保留
- **库侧条件补齐自动转产物**：阻断项每轮重新判定，算子登记好/数据接进来后无需改字典即自动落产物
- 阻断项自动归类成 `todo/{operators,fields,data,definitions,duplicates}.md` 需求单
- 状态文件 `_state.json` 记首次发现、最近编译/验证、指纹、产物哈希、变更历史、最近 20 次运行
- `--export` 把 READY 产物导出成干净的 `submissions/<slug>/` 三文件树；`submission_index.csv` 记全量明细
- 实测：87 条 → `NEW 87`/21 个产物；重跑 `UNCHANGED 87`/0 写出；模拟新增 5 条 → 23 个目录、
  重复检测 2 组；只改 1 条表达式 → `CHANGED 2`/写出 1 个；重名 → `vol_20` + `vol_20_ad83c6` 稳定不复用
- 测试 68 → **77**；文档更新 [docs/target_agentmatrix.md](docs/target_agentmatrix.md)

## 0.5.0 — 五期：目标适配编译器（AgentMatrix 提交目录）

按对方 `submissions/` 的读取方式做了一套编译器：表达式 → `factor.py` / `spec.json` / `test_factor.py`。

- 新增 `factor_ops.target_agentmatrix`：命名、字段落底、`spec.json` 生成、按文件可跑的测试生成（含黄金值）
- 字段落底：`returns → close`、`vwap → amount + volume`、`turn → turnover_rate`、`index_returns → index_returns`；
  `required_fields` 只写面板真实存在的列，避免对方 `field_mapping_match` 误判
- 编译分类：`COMPILED` / `COMPILED_DEMO_BLOCKED` / `BLOCKED_{EMPTY,SYNTAX,OP,FIELD,WINDOW,DATA}`，逐条留原因
- 新增工具 `tools/compile_agentmatrix.py`（批量编译，只写 `build/`）与
  `tools/verify_agentmatrix_bundles.py`（七项检查：spec 契约、自包含、demo 面板、单测、对方 `validate_submission`、真实面板逐点一致性）
- 字典 87 条：21 条编译成功（15 条 demo 可执行 + 6 条缺 turn/index_returns），66 条逐条给出阻断原因
- 21 条产物验证：spec 21/21、自包含 21/21、单测 21/21、真实面板一致性 21/21（`max_abs_diff = 0.0`、缺失掩码 0 处不符）
- 测试 56 → **68**；文档新增 [docs/target_agentmatrix.md](docs/target_agentmatrix.md)

## 0.4.0 — 四期：表达式编译成验证器可跑的 factor.py + 方言互译

- 新增 `factor_ops.codegen`：DSL → 自包含 `compute(panel)`，只依赖 numpy/pandas，与 `evaluate` 逐点一致
- 新增 `factor_ops.dialects`：GTJA 大写方言互译（`ts_mean→MEAN`、`ols_slope→REGBETA` 等），缺口单独报
- 新增 `tools/emit_submission.py`（单条表达式 → 提交三文件）与 `tools/crosscheck_dialects.py`（方言对拍）
- 实测：生成代码 21/21 与引擎逐点一致；方言直译 9/15 一致，补 `DELAY` 注册后 14/15
- 测试 46 → **56**；文档新增 `docs/dialect_compatibility.md`、`docs/codegen_parity.csv`

## 0.3.0 — 三期：分组/截面/时序补齐 + PIT 财务接入

新增 9 个算子（登记 24 个）：`avg` `ts_rank` `ts_count` `sign` `winsorize` `industry_mean` `industry_median` `neutralize` `group_rank`。

- 分组算子按 (date, group) 双维分组；分组字段缺失返回缺失，**不并入「其它」组**
- 新增 `attach_pit_financials`（只按 ann_date 做 as-of 合并，公告日前一律缺失，专门有测试锁前视偏差）
  与 `attach_industry`；字段契约扩到 27 个（含财务/分析师/持仓/行业字段及阻断条件）
- 阻断诊断从「不知道缺什么」变成可分类：25 条只差数据、7 条属模型流程、3 条定义不全、1 条窗口未绑定
- 表达式路径支持分类字段作为分组键（`industry` 不强制转数值）；测试 31 → **46**；覆盖率维持 21（数据未到，算子已就绪）

## 0.2.0 — 二期：回归与截面算子

新增 7 个算子（登记表 15 个）：`ols_slope` `ols_resid` `resid_std` `correlation` `ts_median` `rank` `zscore`。

- 回归走矩法定式（`beta = (E[xy]-E[x]E[y])/(E[x²]-E[x]²)`），与 `numpy.linalg.lstsq` 逐点一致（rel 1e-9），50 万行不慢
- 明确区分两种残差口径：`ols_resid`（pointwise 序列）与 `resid_std`（windowwise，一段窗口一个数）
- 截面算子 `rank` / `zscore` 按 date 分组，与时序 `ts_rank` 严格分开
- 字典覆盖率 19 → **21** 条（解锁 `BETA_252`、`IVOL_60_MKT`）
- 与既有真值对照：`IVOL_60_MKT` 完全吻合（0 处不一致）、`BETA_252` 仅 0.34% 边界行偏差
- 修复：滚动算子的窗口参数位置不同（`ols_*` 是第 3 个参数），扫描器曾误判成「窗口未绑定」
- 测试 20 → **31** 个

## 0.1.0 — 首版

8 个算子（`delay` `ts_mean` `ts_std` `ts_max` `abs` `sqrt` `log` `max`）+ 白名单表达式引擎 + 覆盖率与真值对照工具。
字典 87 条中 19 条跑通；真值对照发现 MOM 倒数口径、VOL ddof 差异两个问题。
