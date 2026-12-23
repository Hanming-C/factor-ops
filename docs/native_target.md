# 目标原生提交（native target）

编译器现在有两条产物路径。区别只有一句：**算不算目标自己的算子**。

| 路径 | 命令 | 产物是什么 | 能不能说"验证器看得懂" |
|---|---|---|---|
| 自包含（0.9 起） | `tools/agentmatrix_sync.py` | 生成一份独立 Python 实现，三文件齐全 | 只能说"能跑"，不能说"用的是目标算子" |
| 原生（1.0 起） | `tools/native_sync.py` | 生成 GTJA 风格公式 + 一个 `compute` 转调目标 `compile_formula` | 能：公式先在目标解析器里解析成功，再在目标算子库上算出值 |

## 当前独立库接入

[ashare-ops](../src/ashare_ops/README.md) 支持另一种显式接入：预装包后用 `make_factor` 暴露 `compute(panel)`。下文是原生路径的历史说明。现有补丁另注册 `TS_PRODUCT`，复用上游函数。`avg` 取两端均值，不是 `MEAN`。

## 一、上游锁定

`upstream/agentmatrix-research` 是只读子模块，版本记在 `upstream/LOCK.json`
（当前 `64c063a`，Apache-2.0）。升级上游必须重跑测试与全量同步，比对差异后再改锁文件。

```bash
git submodule update --init --depth 1        # 首次
python3 -m pytest tests/test_native.py -q    # 子模块缺失时这些用例整体 skip
```

## 二、公式怎么降级

本库算子 → 目标词汇。目标端只认这些名字：

| 本库 | 目标 | 说明 |
|---|---|---|
| `ts_mean` | `MEAN` | 满窗 `min_periods`，与目标一致 |
| `stddev` / `ts_std` | `STD` | `ddof=0`，与目标一致 |
| `ts_sum` / `ts_max` / `ts_min` | `SUM` / `MAX` / `MIN` | 窗口算子 |
| `delta` / `ts_delta` | `DELTA` | |
| `rank` / `ts_rank` | `RANK` / `TS_RANK` | 截面 pct 平均秩 |
| `correlation` / `ts_corr` | `CORR` | |
| `ols_slope` | `REGBETA` | 目标为满窗含截距回归 |
| `log` / `abs` / `sign` | `LOG` / `ABS` / `SIGN` | |
| `delay` | `(x - DELTA(x, d))` | 目标没有 DELAY，用差分恒等展开；数值已逐点验证等于真实滞后 |
| `sqrt(x)` | `(x ^ 0.5)` | 非负输入等价；负输入两端口径不同，见"已知差异" |

字段：已登记字段按目标规则落地——`close → CLOSE → 列 close`，
`turn → TURNOVER_RATE → 列 turnover_rate`，`float_shares` 用同名列。
`vwap` 在目标端是现算的（`amount / volume`），所以 `required_fields` 写这两列而不是 `vwap`。

无法表达的一律**报缺口，不改语义**：`zscore`、`ts_median`、`winsorize`、
逐元素 `min/max`、`industry_mean/median`、`group_rank`、`neutralize`、
`count`、`ols_resid`、`multi_resid`、`resid_std`、`vector_mean/std`、`peer_median25`。
缺口写进 `native_gaps.json` 的 `operators`，就是下一轮要补的算子清单。

## 三、产物与状态

```
build/native_bundles/<slug>/{factor.py, spec.json, test_factor.py}
build/native_bundles/native_report.json   逐条明细（含目标验证器原始 checks 与评估指标）
build/native_bundles/native_gaps.json     算子缺口 / 字段缺口
```

| 状态 | 含义 |
|---|---|
| `NATIVE_VERIFIED` | 目标编译器解析通过、目标算子算出值、与本库引擎逐点一致、目标 `validate_submission` 通过 |
| `NATIVE_DATA` | 公式进了目标词汇，但目标 demo 面板没有这些列（基本面/分析师）→ 等真实数据 |
| `NATIVE_DEMO_WINDOW` | 窗口长于 demo 面板（320 日）→ 换长面板再验 |
| `NATIVE_MISMATCH` | 两套实现数值或缺失位置不一致，**必须查**，不许用容差掩盖 |
| `NATIVE_UNVERIFIED` | 目标能算，本库引擎没有对应字段口径，交叉核对做不了（明说，不当通过） |
| `NATIVE_FAILED` | 目标环境里跑不起来 |
| `BLOCKED_UPSTREAM_OP` | 差算子（进缺口清单） |
| `BLOCKED_FIELDS` | 差字段定义（进字段待办） |
| `BLOCKED_WINDOW` | 窗口参数没绑定到具体数值（如 `stddev(surprise, n)`） |
| `BLOCKED_SYNTAX` | 原文不是可计算表达式（含文字说明/省略号） |
| `BLOCKED_EMPTY` | 没有计算表达式 |

## 四、三道闸门

1. **目标解析**：`to_native()` 当场调目标 `compile_formula`，解析失败即 `BLOCKED_UPSTREAM_PARSE`
   ——这是编译器的 bug，不是数据的锅，必须清零。
2. **目标执行 + 逐点比对**：同一块 demo 面板上，目标算子与本库引擎逐点比，
   报 `mask_mismatch`、`max_rel_diff`、`worst_row`。
3. **目标验证器本体**：`run_upstream_validator()` 直接跑上游 `validate_submission`，
   拿它自己的 `checks` 与 `coverage_ratio / rank_ic_mean / ...`。

## 五、已知差异（不掩盖）

- `ols_slope` vs `REGBETA`：目标回归在窗口内允许少量缺失（`valid.sum() >= 2`），
  本库要求满窗。同一只股票会在"第一个可选窗口"那一根 bar 上出现一处缺失位置差异，
  数值本身一致（`max_rel_diff < 1e-15`）。要不要统一口径需要研究侧拍板，代码不擅自改。
- `sqrt` 负输入：目标 `signed_power` 返回负根，本库返回缺失。只对非负输入等价。
- 逐元素 `max/min`：目标只有窗口版 `MAX/MIN`，没有逐元素版，因此
  `max(std, 1e-8)` 这类写法无法原样表达，直接报缺口。

## 六、补齐目标算子库

缺口不是终点：能补的算子按上游风格实现并做成**只增不改**的补丁，放在
[`integrations/agentmatrix/`](../integrations/agentmatrix/README.md)。

```bash
python3 tools/build_operator_patch.py       # 生成补丁 + 自检能否套上 + 15 项探测
python3 tools/operator_parity.py            # 新增算子 vs 本库引擎逐点比对
python3 tools/verify_operator_patch.py --save reports/operator-patch   # 补丁前后全量对照
```

实测（同一份字典、同一上游 commit）：

| | 进目标词汇 | 过目标验证器 | 缺的算子 |
|---|---:|---:|---|
| 补丁前 | 43 / 62 | 17 | 13 个 |
| 补丁后 | **53 / 62** | **20** | 5 个（全是模型/映射类，不是算子） |

新增算子与本库引擎逐点比对：15/15 通过，最大相对差 2.3e-09（其余 0.0）。
用到新算子的生成物会在 `spec.json` 里写 `依赖算子补丁：…`，机器可读字段是 `requires_patch`。

## 七、结果与展示

- 结果快照（含 43 份产物与逐条明细）：[`reports/native/`](../reports/native/README.md)
- 在线对照页（每张卡片第 ④ 栏即原生通道）：<https://hanming-c.github.io/factor-catalog/agentmatrix/>
- 页面由 `tools/render_agentmatrix_view.py --native-report build/native_bundles/native_report.json` 生成；
  原生通道的统计只来自 `native_report.json`，页面不手工写数字。

## 八、验收命令

```bash
# 全量：编译 + 目标算子 + 逐点比对 + 目标验证器
python3 tools/native_sync.py --out build/native_bundles

# 只体检词汇覆盖（快，不跑目标）
python3 tools/native_sync.py --compile-only --require-complete   # 有缺口就退出 1
```
