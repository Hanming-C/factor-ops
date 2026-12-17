# 每周流水线（全自动）

一条命令把「字典有新因子」推到「编译 + 目标验证 + 报告 + 上站点」走完。

```bash
python3 tools/weekly_pipeline.py                 # 本地全跑，不发布
python3 tools/weekly_pipeline.py --publish       # 再发布到自己的两个仓库
python3 tools/weekly_pipeline.py --panel <panel.parquet> --benchmark <index.parquet>   # 连真面板验证一起跑
```

定时任务：**每周一 10:00**（`~/.hermes/scripts/weekly_factor_pipeline.sh`），排在
09:00 高校论文、09:30 券商研报两个抓取任务之后——抓取负责把新因子写进字典，本流水线负责把字典变成
可提交、可验证的产物。抓取没完成时流水线照跑，并在摘要里如实反映字典当时的状态，不把旧快照当新增。

## 一、五个阶段

| 阶段 | 动作 | 失败时会怎样 |
|---|---|---|
| 自包含编译 | `tools/agentmatrix_sync.py`（无真面板时只编译） | 打印退出码与最后几行日志 |
| 原生编译与验证 | `tools/native_sync.py`：降级到目标词汇 → 目标算子执行 → 与本地引擎逐点比对 → 目标 `validate_submission` | 同上 |
| 原生编译与验证（含算子补丁） | 把 `integrations/agentmatrix/*.patch` 套到上游的一份**临时拷贝**上再跑同一遍（子模块保持干净） | 同上 |
| 算子缺口清单 | 对比上面两组结果：补丁盖住的 / **还需要补的** / 需要研究侧给口径的，写成 `reports/native/operator_gap_worklist.{md,json}` | 同上 |
| 渲染对照页 | `tools/render_agentmatrix_view.py` | 同上 |
| 留档 | 报告 + 各因子产物复制进 `reports/native/`（默认，可用 `--archive-dir` 改） | 同上 |
| 取数清单 | 把「等真实列」的因子汇总成 `reports/native/data_needs_by_column.csv` / `data_needs_by_factor.csv` / `data_needs.json` | 同上 |
| 发布 | 只推自己的 `Hanming-C/factor-ops` 与 `Hanming-C/factor-catalog` | 同上 |

任一阶段失败 → 打印**卡在哪一段**、原因、以及常见排查方向，退出码非零。

## 二、增量检测

状态文件 `~/Desktop/quant_research/pipeline_state.json` 记录每条因子的
`factor_id | calc_expr | name_cn` 指纹。每次运行比对，得到**新增 / 变更 / 移除**，
写进摘要首行——这样"这周到底多了什么"不需要人翻字典。

## 三、摘要长什么样

```
本周同步：新增 0 条、变更 0 条、移除 0 条。
原生通道：62 条有公式 → 43 条进目标词汇、17 条过目标验证器。
目标还没有的算子（可用 tools/build_operator_patch.py 补）：ZSCORE×1、TS_MEDIAN×1…
需模型/映射实现（不是算子问题）：7 条。
等真实基本面列的：24 条。
两端口径有差异、需要你拍板的：1 条。
发布：factor-ops → 65f829b；factor-catalog → 5780986
各阶段：自包含编译 完成；原生编译与验证 17/62 过目标验证器；渲染对照页 完成；留档 43 份产物 / 83 KB 报告；发布 完成
```

摘要同时写到 `build/native_bundles/weekly_summary.txt`，并作为定时任务的投递内容进收件箱。

## 四、算子缺口不许搁置（硬要求）

每周跑顺序是「基线上游」一遍、「基线上游 + 我们的算子补丁」再一遍，然后三分类：

| 类别 | 含义 | 流水线行为 |
|---|---|---|
| 补丁已盖住 | 我们的扩展算子已经实现，只等上游合入 | 记入清单，不算失败 |
| **还需要补的** | 补丁也没盖住 | **退出码非零**（周任务算未完成），并写清单：算子名、涉及因子、表达式、**字典里的原文定义与出处** |
| 需要研究侧给口径 | 模型/映射类、未绑定窗口、原文非公式 | 列出并说明缺什么，不自己拍板 |

定时任务会接着按清单把算子补上：登记本库算子 → 加进 `integrations/agentmatrix/operators_ext.py`
→ `build_operator_patch.py` 重新生成补丁 → `operator_parity.py` 逐点比对必须一致 →
重跑流水线。**有公式的因子都要跑通**，缺算子就补算子，不能停在"报告里提一句"。

## 五、自动化的边界（故意的）

| 不自动 | 原因 |
|---|---|
| 向老师仓库提交（fork + PR） | 对外动作，必须由使用者决定 |
| 补新算子的数学定义 | 需要读原文、定口径，是开发与决策动作；但"发现缺口并列出该补哪个算子"是自动的 |
| 口径分歧的裁定（例如回归缺失处理） | 研究决定，流程只列出并标注，不自己改 |
| 模型/映射类记录（`dl_predict`、`sde_vol`、`expected_component`、`fama_macbeth`、`map_to_equity`） | 不是算子库能补的，归 `BLOCKED_MODEL` 单独列出 |

## 五、与上游的关系

* `upstream/agentmatrix-research` 是**只读**子模块，锁在 `upstream/LOCK.json` 的 commit；
  流水线会检查它是否可用，缺失时提示 `git submodule update --init --depth 1`。
* 上游升级后，`tests/test_native.py`、`tests/test_operator_patch.py` 与
  `tools/verify_operator_patch.py` 会告诉我们哪里变了——**先测再换锁**。
* 算子补丁（`integrations/agentmatrix/`）是加法式改动，合入与否由使用者决定；
  用到补丁算子的产物会在 `spec.json` 里标注 `依赖算子补丁：…`。
