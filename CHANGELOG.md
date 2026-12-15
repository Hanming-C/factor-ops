# 变更记录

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
