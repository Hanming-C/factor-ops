# 变更记录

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
