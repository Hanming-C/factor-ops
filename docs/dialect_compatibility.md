# 与老师验证器的公式方言兼容性

结论先说：**不能直接把我们的表达式喂给验证器，但能适配，而且已经有两条可用通路。**

- 通路一（推荐）：我们的表达式 → `codegen` 编译成 `factor.py`（自包含，只依赖 numpy/pandas），
  走验证器真正的提交入口 `submissions/<name>/{factor.py, spec.json, test_factor.py}`。
  实测 21/21 条表达式与 `factor_ops.evaluate` **逐点一致（diff=0，缺失掩码相同）**。
- 通路二：把表达式翻译到他的 GTJA 方言，用 `formula_compiler` 当第二套实现做交叉校验。
  现状 15 条样例中 **9 条一致 + 5 条因缺 DELAY 无法编译**；他那份代码里 `ts_delay` 已实现但**没注册**，
  补一行 `fc._PANEL_OPERATORS["DELAY"] = ("ts_delay", 1)` 后变成 **14/15 一致**，只剩 `resid_std` 缺失。

## 一、验证器到底吃什么

| 入口 | 文件 | 能表达的公式 | 备注 |
|---|---|---|---|
| 提交入口 | `submissions/<name>/factor.py` | **任意 Python**（`compute(panel) -> Series`） | `spec.json.formula` 只是给人看的元数据，**不参与计算** |
| 内置因子库 | `research_core/factor_lab/formula_compiler.py` | GTJA191 风格公式串 `(-1 * CORR(RANK(DELTA(LOG(VOLUME),1)), ...))` | 我们表达式要经翻译才能进来 |
| 声明式门配置 | `configs/validation_gates.yaml` | 只有 3 种 `transform`：`rolling_mean` / `rolling_mean_log` / `negative_pct_change` | 其他抛 `Unsupported factor transform`，表达不了复合公式 |

所以真正的兼容点只有一个：**`factor.py` 里的 `compute(panel)` 契约**。我们的表达式引擎完全可以产出它。

## 二、方言对照

| 我们 | 他的方言 | 状态 |
|---|---|---|
| `ts_mean(x,d)` `ts_std(x,d)` `ts_max` `ts_min` `ts_sum` `ts_rank` | `MEAN` `STD` `MAX` `MIN` `SUM` `TS_RANK` | 直译，数值 100% 一致 |
| `delta(x,d)` | `DELTA(x,d)` | 直译 |
| `delay(x,d)` | `DELAY`（`ts_delay` 已实现，未注册） | **需他补一行** |
| `rank` `correlation` `ols_slope` `abs` `log` `sign` | `RANK` `CORR` `REGBETA` `ABS` `LOG` `SIGN` | 直译 |
| `neutralize(x, industry)` | `INDNEUTRALIZE(x, industry)` | 语义相近（都只去均值） |
| `sqrt(x)` | 无 SQRT | 改写为 `(x)^0.5`（保号乘幂，非负值等价） |
| 逐元素 `max(a,b)` / `min(a,b)` | 无（`MAX`/`MIN` 是窗口统计） | 改写为比较+算术组合；`IF` 只在顶层生效，函数参数里走不通 |
| `ols_resid` `resid_std` | 无 | **真缺口**：只有斜率，没有残差 |
| `ts_median` `avg` `ts_count` `zscore` `winsorize` `industry_mean` `industry_median` `group_rank` | 无 | **真缺口**（8 个） |

字段：他默认映射 `OPEN/HIGH/LOW/CLOSE/VOLUME/AMOUNT/VWAP/RETURNS`；我们的 `turn`、`index_returns`、
`float_shares` 需要经 `field_map` 显式补上，并且面板里要有对应列。

## 三、实测矩阵

面板：沪深300 前 40 只 × 2019-01..2026-08（真实行情）。对比：我们 `evaluate` vs 他的 `compile_formula`。

| 场景 | 结果 | 明细 |
|---|---|---|
| 不补 DELAY（现状） | 9 一致 / 5 编译失败 / 1 方言缺失 | 失败全是 `NameError: DELAY` |
| 补一行 DELAY 注册 | **14 一致 / 1 方言缺失** | 偏差全为 0，`BETA_252` 偏差 1.3e-15；缺的只剩 `resid_std` |

复现：`python3 tools/crosscheck_dialects.py --repo <他的仓库> --panel ... [--register-delay]`

## 四、codegen 通路（已验证）

```bash
python3 tools/emit_submission.py --name vol_20 \
  --expression "ts_std(returns, 20) * sqrt(252)" \
  --display "20日实现波动率" --out submissions
```

产出三文件，`factor.py` 自带运行时不依赖 `factor_ops`：

- `tests/test_codegen.py`：7 条表达式逐点对照 `evaluate`（缺失掩码 + 数值）
- `docs/codegen_parity.csv`：21 条表达式在真实面板上 diff 全为 0
- 生成的 `test_factor.py` 5 项契约测试全部通过（索引对齐 / 乱序一致 / 预热 NaN / 空面板 / 缺列）

### 已知摩擦（不在我们这侧）

1. **demo 面板只有 60 个交易日**：`MOM_12_1`（252 日）、`VOL_60`、`REV_3M` 在 demo 上非空为 0，
   会被判 coverage 失败。建议 CI 按 `spec.metadata.min_history_days` 拉长面板。
2. **demo 面板没有 `turn` / `index_returns`**：换手率与 Beta 类因子会报 `E_MISSING_FIELD`（他的 `turnover_20d` 同样如此）。
3. **CI 有一个现成的 import bug**：`scripts/ci_factor_validate.py:168` 从 `factor_lab.evaluation` 导入
   `summarize_factor_frame`，但该函数在整个仓库不存在 —— 任何 submissions PR 一跑 CI 就会 ImportError。

## 五、建议

1. **对接先走 `factor.py`**：不受方言缺口影响，语义由我们的引擎保证，且已验证与本地算值一致；
2. **方言只做交叉校验**：把译式交给 `formula_compiler` 再算一遍，多一套实现兜底；
3. 想让他那边长期吃我们的公式，最小补丁是：注册 `DELAY`（1 行）、加 `SQRT`（1 行）、
   再加 `RESID_STD`（`var_y - beta^2 var_x` 的开方，约 8 行）——这三条覆盖到我们 21 条里的 21 条；
4. 别指望 `validation_gates.yaml` 的声明式通道：它只有 3 个 transform 枚举，本质不是公式语言。
