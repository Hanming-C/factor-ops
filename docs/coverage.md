# 覆盖率报告（自动生成，勿手改）

- 字典因子总数：**87**
- 首版可解析并跑通（RAN_OK）：**21**
- 静态可解析（SUPPORTED，未跑数）：**0**
- 被阻断合计：**66**

## 状态分布

| 状态 | 数量 | 含义 |
|---|---|---|
| FIELD_UNAVAILABLE | 25 | 字段已登记但数据源没有 |
| EMPTY | 25 | 字典没有计算表达式 |
| RAN_OK | 21 | 已用真实面板算出非空值 |
| MISSING_OP | 7 | 含未登记算子 |
| MODEL_OR_PROSE | 5 | 不是单因子表达式（赋值、说明文字、模型调用） |
| UNKNOWN_FIELD | 3 | 含未登记字段 |
| UNBOUND_WINDOW | 1 | 滚动窗口不是常量 |

## 算子使用面（字典全量，静态统计）

| 算子 | 涉及表达式数 | 是否已发布 |
|---|---|---|
| delay | 17 | 是 |
| ts_mean | 11 | 是 |
| sqrt | 4 | 是 |
| stddev | 4 | 是 |
| avg | 4 | 是 |
| ts_std | 3 | 是 |
| max | 3 | 是 |
| industry_mean | 3 | 是 |
| ols_resid | 2 | 是 |
| abs | 2 | 是 |
| ts_sum | 2 | 是 |
| ts_max | 1 | 是 |
| ols_slope | 1 | 是 |
| log | 1 | 是 |
| zscore | 1 | 是 |
| industry_median | 1 | 是 |
| ts_median | 1 | 是 |

## 首版跑通的因子

| 因子 | 表达式 | 非空率 |
|---|---|---|
| HM:IVOL_60_MKT | `stddev(ols_resid(returns, index_returns, 60), 60) * sqrt(252)` | 0.9334 |
| HM:AMPLITUDE_20 | `ts_mean((high - low) / delay(close, 1), 20)` | 0.9888 |
| HM:MAXRET_20 | `ts_max(returns, 20)` | 0.9888 |
| HM:TURNOVER_CHANGE | `ts_mean(turn, 20) / ts_mean(turn, 252) - 1` | 0.8537 |
| HM:VOL_20 | `ts_std(returns, 20) * sqrt(252)` | 0.9888 |
| HM:VOL_60 | `ts_std(returns, 60) * sqrt(252)` | 0.9664 |
| HM:TURNOVER_20 | `ts_mean(turn, 20)` | 0.9822 |
| HM:TURNOVER_VOL_60 | `ts_std(turn, 60) / max(ts_mean(turn, 60), 1e-8)` | 0.9600 |
| HM:BETA_252 | `ols_slope(returns, index_returns, 252)` | 0.8590 |
| HM:MOM_12_1 | `delay(close, 21) / delay(close, 252) - 1` | 0.8590 |
| HM:REV_3M | `-(close / delay(close, 63) - 1)` | 0.9648 |
| HM:AMIHUD_20 | `ts_mean(abs(returns) / amount, 20)` | 0.9888 |
| HM:INTRADAY_REV_20 | `-ts_mean(close / open - 1, 20)` | 0.9894 |
| HM:NRET_20 | `ts_mean(open / delay(close, 1) - 1, 20)` | 0.9888 |
| HM:REV_1M | `-(close / delay(close, 21) - 1)` | 0.9883 |
| HM:SHADOW_RATIO_20 | `ts_mean((close - low) / max(high - low, 1e-8), 20)` | 0.9894 |
| HM:KPLUS_20 | `ts_mean((2 * close - high - low) / delay(close, 1) - (open / delay(close, 1) - 1), 20)` | 0.9888 |
| HM:MOM_6_1 | `delay(close, 21) / delay(close, 126) - 1` | 0.9295 |
| HM:PLUS_20 | `ts_mean((2 * close - high - low) / delay(close, 1), 20)` | 0.9888 |
| HM:长期动量 MOM_24_1 | `delay(close, 21) / delay(close, 504) - 1` | 0.7181 |
| HM:PEAD_21 | `ts_sum(returns - index_returns, 21)  # 从公告后第 1 个可交易日开始累计` | 0.9883 |

## 被阻断的因子与原因

| 因子 | 状态 | 原因 |
|---|---|---|
| HM:SIZE_FLOAT | FIELD_UNAVAILABLE | 数据源缺字段：float_shares |
| HM:综合量价因子（16个高频量价合成） | MODEL_OR_PROSE | 不是单因子表达式：E_SYNTAX: invalid syntax. Perhaps you forgot a comma? |
| HM:固定日历增强成长因子 Growth_Cal_LHN | EMPTY | 字典未提供计算表达式 |
| HM:交易行为合成因子（开源金工） | EMPTY | 字典未提供计算表达式 |
| HM:可解释ML因子（XGBoost+SHAP 分解，A股） | EMPTY | 字典未提供计算表达式 |
| HM:产能周期文本因子 | MODEL_OR_PROSE | 不是单因子表达式：E_SYNTAX: 只允许数值常量 |
| HM:研报文本复合因子 | MODEL_OR_PROSE | 不是单因子表达式：E_SYNTAX: 只允许数值常量 |
| HM:深度学习全频段融合因子 | MISSING_OP | 未登记算子：dl_predict |
| HM:Score_v5 深度学习因子 | MISSING_OP | 未登记算子：dl_predict |
| HM:GAN_GRU 因子 | MISSING_OP | 未登记算子：dl_predict |
| HM:结构化情绪因子（特征解释 vs 残差） | MODEL_OR_PROSE | 不是单因子表达式：E_SYNTAX: invalid syntax. Perhaps you forgot a comma? |
| HM:VolSDEFactor 符号波动率因子 | MISSING_OP | 未登记算子：sde_vol, symbolic_regression |
| HM:宏观新闻跳跃风险因子 | MISSING_OP | 未登记算子：fama_macbeth |
| HM:同行相对现金盈利 PR-CP | FIELD_UNAVAILABLE | 数据源缺字段：cfo_ttm, rd_ttm, ta |
| HM:预期特质波动率 Expected IVOL | MISSING_OP | 未登记算子：expected_component |
| HM:债券信号股票因子 | MISSING_OP | 未登记算子：map_to_equity, pca |
| HM:总量净股票发行 NSI | FIELD_UNAVAILABLE | 数据源缺字段：cap, net_issuance |
| HM:Kronos 时序模型直接预测因子 | EMPTY | 字典未提供计算表达式 |
| HM:Kronos 向量回归因子 | EMPTY | 字典未提供计算表达式 |
| HM:ViT 视觉模型 K线因子 | EMPTY | 字典未提供计算表达式 |
| HM:行业12个月动量因子 | EMPTY | 字典未提供计算表达式 |
| HM:行业低自由流通换手因子 | EMPTY | 字典未提供计算表达式 |
| HM:行业ROE同比改善因子 | EMPTY | 字典未提供计算表达式 |
| HM:行业分析师预期3个月修正因子 | EMPTY | 字典未提供计算表达式 |
| HM:Amihud 非流动性因子（A股十分组） | EMPTY | 字典未提供计算表达式 |
| HM:换手率流动性因子（A股十分组） | EMPTY | 字典未提供计算表达式 |
| HM:流动性复合得分因子 | EMPTY | 字典未提供计算表达式 |
| HM:投资者因子 SophMinusOther（机构持仓） | EMPTY | 字典未提供计算表达式 |
| HM:Auto-Alpha 自动因子库（框架型） | EMPTY | 字典未提供计算表达式 |
| HM:AlphaRLM 文献驱动符号因子 | EMPTY | 字典未提供计算表达式 |
| HM:60特征 ML 随机折扣因子（SDF） | EMPTY | 字典未提供计算表达式 |
| HM:盈利-现金流-应计分解因子（A股） | EMPTY | 字典未提供计算表达式 |
| HM:非经常性损益 NRGLs 因子 | EMPTY | 字典未提供计算表达式 |
| HM:SVR 多周期趋势因子（A股） | EMPTY | 字典未提供计算表达式 |
| HM:成长板 ML 收益预测因子 | EMPTY | 字典未提供计算表达式 |
| HM:成长板特质波动率因子 | EMPTY | 字典未提供计算表达式 |
| HM:异常分析师覆盖度因子（A股） | EMPTY | 字典未提供计算表达式 |
| HM:显著性变化因子（A股） | EMPTY | 字典未提供计算表达式 |
| HM:滚动日历增强成长因子 Growth_Cal_Roll | EMPTY | 字典未提供计算表达式 |
| HM:BP | FIELD_UNAVAILABLE | 数据源缺字段：cap, equity |
| HM:EP_TTM | FIELD_UNAVAILABLE | 数据源缺字段：cap, np_ttm |
| HM:SP_TTM | FIELD_UNAVAILABLE | 数据源缺字段：cap, rev_ttm |
| HM:CFP_TTM | FIELD_UNAVAILABLE | 数据源缺字段：cap, cfo_ttm |
| HM:DIVYIELD | FIELD_UNAVAILABLE | 数据源缺字段：cap, dividend_12m |
| HM:ROE_TTM | FIELD_UNAVAILABLE | 数据源缺字段：equity, np_ttm |
| HM:ROA_TTM | FIELD_UNAVAILABLE | 数据源缺字段：np_ttm, ta |
| HM:GPOA | FIELD_UNAVAILABLE | 数据源缺字段：cogs_ttm, rev_ttm, ta |
| HM:CFO_NI | FIELD_UNAVAILABLE | 数据源缺字段：cfo_ttm, np_ttm |
| HM:ACCRUALS | FIELD_UNAVAILABLE | 数据源缺字段：cfo_ttm, np_ttm, ta |
| HM:LEV | FIELD_UNAVAILABLE | 数据源缺字段：ta, total_liab |
| HM:REV_YOY | FIELD_UNAVAILABLE | 数据源缺字段：rev_q |
| HM:NP_YOY | FIELD_UNAVAILABLE | 数据源缺字段：np_q |
| HM:ROE_DELTA_YOY | FIELD_UNAVAILABLE | 数据源缺字段：roe_q |
| HM:GROSSPROFIT_YOY | FIELD_UNAVAILABLE | 数据源缺字段：gp_q |
| HM:NP_ACCEL | FIELD_UNAVAILABLE | 数据源缺字段：np_yoy |
| HM:SUE | UNKNOWN_FIELD | 未登记字段：n |
| HM:EPS_REV_3M | FIELD_UNAVAILABLE | 数据源缺字段：eps_fy1 |
| HM:ANALYST_UPDOWN_3M | FIELD_UNAVAILABLE | 数据源缺字段：n_cover, n_down, n_up |
| HM:EST_DISPERSION | UNBOUND_WINDOW | 滚动窗口未绑定为常量 |
| HM:TARGET_RETURN | FIELD_UNAVAILABLE | 数据源缺字段：target_price |
| HM:INDUSTRY_MOM_12_1 | UNKNOWN_FIELD | 未登记字段：mom_12_1 |
| HM:IVOL_60 | UNKNOWN_FIELD | 未登记字段：factor_returns |
| HM:DIV_STABILITY | MODEL_OR_PROSE | 不是单因子表达式：E_SYNTAX: invalid decimal literal |
| HM:FUND_HOLD_DELTA | FIELD_UNAVAILABLE | 数据源缺字段：free_float_cap, fund_hold_mv |
| HM:PLEDGE_RATIO | FIELD_UNAVAILABLE | 数据源缺字段：held_shares, pledged_shares |
| HM:SHARECOUNT_CHANGE | FIELD_UNAVAILABLE | 数据源缺字段：holders |
