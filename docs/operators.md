# 算子清单（自动生成，勿手改）

| 算子 | 中文名 | 分类 | 签名 | 别名 | 示例 |
|---|---|---|---|---|---|
| abs | 绝对值 | math | `abs(x) -> Series` | — | `abs(returns)` |
| avg | 期初期末均值 | time_series | `avg(x, n) -> Series` | — | `np_ttm / avg(equity, 2)` |
| correlation | 滚动相关系数 | statistics | `correlation(x, y, d) -> Series` | ts_corr | `correlation(close, volume, 20)` |
| covariance | 滚动样本协方差 | time_series | `covariance(x, y, d) -> Series` | ts_covariance | `covariance(close, open, 20)` |
| decay_linear | 线性衰减加权平均 | time_series | `decay_linear(x, d) -> Series` | — | `decay_linear(close, 5)` |
| delay | 时间滞后 | time_series | `delay(x, d) -> Series` | ts_delay | `delay(close, 21)` |
| delta | 滞后差分 | time_series | `delta(x, d) -> Series` | ts_delta | `delta(close, 1)` |
| group_rank | 组内排名 | group | `group_rank(x, group="industry") -> Series` | — | `group_rank(close, industry)` |
| industry_mean | 行业均值 | group | `industry_mean(x, group="industry") -> Series` | group_mean | `industry_mean(close, industry)` |
| industry_median | 行业中位数 | group | `industry_median(x, group="industry") -> Series` | group_median | `industry_median(close, industry)` |
| log | 自然对数 | math | `log(x) -> Series` | — | `log(float_shares * close)` |
| max | 逐元素取大 | math | `max(x, y) -> Series` | — | `max(ts_mean(turn, 60), 1e-8)` |
| min | 逐元素最小值 | math | `min(x, y) -> Series` | — | `min(close, open)` |
| multi_resid | 多因子回归当日残差 | time_series | `multi_resid(y, x, d) -> Series` | — | `multi_resid(returns, factor_returns, 60)` |
| neutralize | 分组中性化 | group | `neutralize(x, group="industry") -> Series` | group_neutralize | `neutralize(close, industry)` |
| ols_resid | 滚动 OLS 残差 | regression | `ols_resid(y, x, d) -> Series` | — | `stddev(ols_resid(returns, index_returns, 60), 60) * sqrt(252)` |
| ols_slope | 滚动 OLS 斜率 | regression | `ols_slope(y, x, d) -> Series` | rolling_ols_beta | `ols_slope(returns, index_returns, 252)` |
| peer_median25 | 同行中位数 | statistics | `peer_median25(x) -> Series` | — | `peer_median25(peer_cash_profit_25)` |
| rank | 截面排名 | cross_section | `rank(x) -> Series` | — | `rank(delay(close, 21) / delay(close, 252) - 1)` |
| resid_std | 窗口内残差标准差 | regression | `resid_std(y, x, d) -> Series` | — | `resid_std(returns, index_returns, 60) * sqrt(252)` |
| scale | 截面绝对值和归一化 | cross_section | `scale(x, a=1.0) -> Series` | — | `scale(close)` |
| sign | 符号函数 | math | `sign(x) -> Series` | — | `sign(np_yoy)` |
| sqrt | 平方根 | math | `sqrt(x) -> Series` | — | `sqrt(252)` |
| ts_count | 窗口内有效观测数 | statistics | `ts_count(x, d) -> Series` | count | `ts_count(close, 5)` |
| ts_max | 滚动最大值 | time_series | `ts_max(x, d) -> Series` | — | `ts_max(returns, 20)` |
| ts_mean | 滚动均值 | time_series | `ts_mean(x, d) -> Series` | — | `ts_mean(turn, 20)` |
| ts_median | 滚动中位数 | statistics | `ts_median(x, d) -> Series` | — | `ts_median(target_price, 20)` |
| ts_min | 滚动最小值 | time_series | `ts_min(x, d) -> Series` | — | `ts_min(close, 5)` |
| ts_product | 滚动连乘 | time_series | `ts_product(x, d) -> Series` | product | `ts_product(close, 5)` |
| ts_rank | 时序分位 | time_series | `ts_rank(x, d) -> Series` | — | `ts_rank(volume, 60)` |
| ts_std | 滚动标准差 | statistics | `ts_std(x, d, ddof=0) -> Series` | stddev, ts_std_dev | `ts_std(returns, 20) * sqrt(252)` |
| ts_sum | 滚动求和 | time_series | `ts_sum(x, d) -> Series` | — | `ts_sum(volume, 5)` |
| vector_mean | 同一时点向量均值 | statistics | `vector_mean(x) -> Series` | vec_avg | `vector_mean(eps_est)` |
| vector_std | 同一时点向量总体标准差 | statistics | `vector_std(x) -> Series` | — | `vector_std(eps_est)` |
| winsorize | 截面去极值 | cross_section | `winsorize(x, lower=0.01, upper=0.99) -> Series` | — | `winsorize(ts_mean(abs(returns) / amount, 20))` |
| zscore | 截面标准化 | cross_section | `zscore(x) -> Series` | — | `zscore(close)` |
