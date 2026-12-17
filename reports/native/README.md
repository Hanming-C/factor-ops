# 原生通道的结果快照

由 `python3 tools/native_sync.py --out build/native_bundles` 生成，本目录是它的快照，
方便不装环境也能直接翻。**不要手工改这里的文件**：改字典、改编译器，然后重跑命令覆盖。

| 文件 | 内容 |
|---|---|
| `native_report.json` | 87 条记录逐条明细：状态、降级后的目标公式、所需面板列、三道闸门的结果、目标验证器自己的 IC/覆盖率 |
| `native_gaps.json` | `operators`：目标算子库还没有的算子；`fields`：还没有字段定义的名字 |
| `bundles/<slug>/` | 43 份原生提交产物（`factor.py` / `spec.json` / `test_factor.py`） |

## 这一批的结论（上游 `64c063a`）

| 状态 | 条数 | 含义 |
|---|---:|---|
| `NATIVE_VERIFIED` | 17 | 目标解析 + 目标算子执行 + 与本库逐点一致 + 目标 `validate_submission` 全过 |
| `NATIVE_DATA` | 24 | 已降级成目标公式，但目标 demo 面板没有这些列（基本面/分析师） |
| `NATIVE_DEMO_WINDOW` | 1 | 窗口长于 demo 面板的 320 个交易日，需换长面板 |
| `NATIVE_MISMATCH` | 1 | `ols_slope` vs `REGBETA`：数值一致、缺失位置差 8 个点（口径待研究侧拍板） |
| `BLOCKED_UPSTREAM_OP` | 17 | 差 8 个算子：`GROUP_MEAN` `MAX2` `MULTIRESID` `REGRESID` `TS_MEDIAN` `VECMEDIAN25` `VECTOR_STD` `ZSCORE`（**已备补丁**，见 `reports/operator-patch/`） |
| `BLOCKED_MODEL` | 7 | 卡在模型/映射实现上，不是算子问题：`dl_predict`×3、`sde_vol`、`expected_component`、`fama_macbeth`、`map_to_equity` |
| `BLOCKED_WINDOW` | 1 | `stddev(surprise, n)` 的 `n` 没绑定 |
| `BLOCKED_SYNTAX` | 1 | 原文是文字描述，不是可计算表达式 |
| `BLOCKED_EMPTY` | 25 | 没有计算表达式 |

62 条有公式 → 43 条（69.4%）进了目标词汇 → 17 条（27.4%）过了目标验证器本体。

补上算子补丁后：**53 条进目标词汇、20 条过目标验证器**，算子缺口清零（对照见 `reports/operator-patch/summary.json`）。

页面版（含逐条四栏对照）：<https://hanming-c.github.io/factor-catalog/agentmatrix/>
