# 目标算子库补齐（加法式补丁）

这个目录是给 `AgentMatrixLab/agentmatrix-research` 的一份**只增不改**的补丁：把公式编译器
词汇表里还缺的算子接上，让"有公式的因子都能被验证器读懂"这件事往前推一步。

| 文件 | 作用 |
|---|---|
| `operators_ext.py` | 新增到 `research_core/factor_lab/` 的算子实现（新文件，不动既有实现） |
| `agentmatrix-operators.patch` | 由 `tools/build_operator_patch.py` 自动生成：新增该文件 + 在 `formula_compiler.py` 里登记新名字 |
| `agentmatrix-operators.patch` 的目标版本 | `64c063a`（见 `upstream/LOCK.json`） |

本轮另把上游已有的 `ts_product` 注册为 `TS_PRODUCT`，不重写算法。共 15 个扩展加 1 个注册项。下方历史快照不含该项；当前逐点对照还包含原生 COV、DECAY_LINEAR、SCALE。

## 一、补丁做了三件事，全是增加

1. 新增 `research_core/factor_lab/operators_ext.py`；
2. 在 `formula_compiler.py` 的 `_PANEL_OPERATORS` 里登记新算子名 → 新实现（表格末尾追加）；
3. 在编译产物的命名空间里绑定这些可调用对象；组内算子沿用既有 `INDNEUTRALIZE` 的写法取分组列名。

没有删除行、没有改动既有算子语义、没有改动 CI、配置或数据契约。生成器会自检这一点：
`tools/build_operator_patch.py` 会用 `git apply --check` 验一遍，`tests/test_operator_patch.py`
里还有一条断言直接检查补丁里不存在删除行。

## 二、补上了哪些算子

| 目标名字 | 语义 | 对应本库算子 |
|---|---|---|
| `ZSCORE` | 截面标准化（当日，总体标准差，有效样本 < 2 或标准差 0 → 缺失） | `zscore` |
| `WINSORIZE` | 截面按当日 1%/99% 分位截断（linear） | `winsorize` |
| `TS_MEDIAN` | 滚动中位数，满窗才出值 | `ts_median` |
| `TS_COUNT` | 窗口内**非缺失**观测个数 | `ts_count` |
| `MAX2` / `MIN2` | 逐元素取大/取小（NaN 传播） | `max` / `min` |
| `GROUP_MEAN` / `GROUP_MEDIAN` / `GROUP_RANK` | 按 `(date, 分组列)` 分组取均值/中位数/百分位 | `industry_mean` / `industry_median` / `group_rank` |
| `REGRESID` | 单因子滚动回归的**当日残差**（满窗、含截距） | `ols_resid` |
| `RESIDUAL_STD` | 窗口内残差标准差 `sqrt(var_y − beta²·var_x)`，ddof=0 | `resid_std` |
| `MULTIRESID` | 多因子滚动回归的当日残差（`x` 列为定序向量，满窗且满秩） | `multi_resid` |
| `VECTOR_STD` / `VECTOR_MEAN` | 同一时点向量的总体标准差 / 均值 | `vector_std` / `vector_mean` |
| `VECMEDIAN25` | 恰好 25 个元素的同行中位数 | `peer_median25` |

命名沿用上游风格（`TS_*` 时序、`GROUP_*` 组内、向量类显式写出来）。**没有复用 `MAX`/`MIN`
做逐元素语义**：上游 `MAX(x,d)` 已经是窗口版，改它的含义会破坏既有公式，所以另给 `MAX2`/`MIN2`。

## 三、凭什么说它们算得对

六道检查，都可复现：

| 检查 | 命令 | 现状 |
|---|---|---|
| 探测：真的编译并调用一次 | `python3 tools/build_operator_patch.py` | 15/15 通过 |
| 逐点比对：目标实现 vs 本库引擎 | `python3 tools/operator_parity.py`（指向打了补丁的拷贝） | 15/15 通过，最大相对差 2.3e-09（其余为 0.0） |
| 端到端：字典全量重新编译+验证 | `python3 tools/verify_operator_patch.py` | 进目标词汇 43 → **53**，过目标验证器 17 → **20** |
| 目标验证器本体 | 同上（内部调用上游 `validate_submission`） | 同上 |
| 单元测试 | `python3 -m pytest tests/test_operator_patch.py -q` | 见仓库 CI 口径 |
| 只增不改 | 同上第一条断言 + 生成时的 `git apply --check` | 通过 |

留档：`reports/operator-patch/summary.json`（before/after 全量对照）、
`reports/operator-patch/after/native_report.json`（补丁后逐条明细）。

## 四、怎么用

```bash
# 看补丁内容
less integrations/agentmatrix/agentmatrix-operators.patch

# 在目标仓库的一份检出上试套（不会推任何东西）
git apply --check -p1 integrations/agentmatrix/agentmatrix-operators.patch
git apply -p1 integrations/agentmatrix/agentmatrix-operators.patch
```

## 五、边界

* 补丁**不含**模型类算子：`dl_predict`、`sde_vol`、`expected_component`、`fama_macbeth`、
  `map_to_equity` 是模型/映射问题，不是算子库能补的，仍然按缺口上报。
* 补丁合入前，用到新算子的因子**不要**往目标仓库提交：生成物里会写一行
  `依赖算子补丁：…`，`native_report.json` 里也有 `requires_patch` 字段，机器可读。
* 既有 `rolling_regression_residual`（宽表口径、窗口内允许少量缺失）**未被改动**；
  新增的 `REGRESID` 是满窗口径（与本库 `ols_resid` 一致）。要不要把既有那个也统一，
  属于研究侧口径决策，代码不擅自改。
* 是否把这个补丁以 PR 形式提交到目标仓库，由使用者决定；本目录只准备内容与证据。
