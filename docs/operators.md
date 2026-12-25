# 算子清单（自动生成，勿手改）

| 算子 | 中文名 | 分类 | 签名 | 别名 | 示例 |
|---|---|---|---|---|---|
| abs | 绝对值 | math | `abs(x) -> Series` | Abs | `abs(returns)` |
| avg | 期初期末均值 | time_series | `avg(x, n) -> Series` | — | `np_ttm / avg(equity, 2)` |
| correlation | 滚动相关系数 | statistics | `correlation(x, y, d) -> Series` | ts_corr, Corr, corr | `correlation(close, volume, 20)` |
| covariance | 滚动样本协方差 | time_series | `covariance(x, y, d) -> Series` | ts_cov, ts_covariance, Cov, cov | `covariance(close, open, 20)` |
| cum_sum | 累计求和 | time_series | `cum_sum(x) -> Series` | CUMSUM, cumsum | `cum_sum(volume)` |
| decay_linear | 线性衰减加权平均 | time_series | `decay_linear(x, d) -> Series` | Decay, WMA, DecayLinear, decay, wma, decaylinear | `decay_linear(close, 5)` |
| delay | 时间滞后 | time_series | `delay(x, d) -> Series` | ts_delay, Ref, Lag, ref, lag | `delay(close, 21)` |
| delta | 滞后差分 | time_series | `delta(x, d) -> Series` | ts_delta, Delta | `delta(close, 1)` |
| ema | 指数移动平均 | time_series | `ema(x, d) -> Series` | EMA | `ema(close, 12)` |
| greater | 逐元素大于 | logic | `greater(x, y) -> Series` | Greater | `greater(close, open)` |
| group_rank | 组内排名 | group | `group_rank(x, group="industry") -> Series` | — | `group_rank(close, industry)` |
| if_else | 条件选择 | logic | `if_else(condition, when_true, when_false) -> Series` | If, IfElse, if, ifelse | `if_else(close > open, close, open)` |
| industry_mean | 行业均值 | group | `industry_mean(x, group="industry") -> Series` | group_mean | `industry_mean(close, industry)` |
| industry_median | 行业中位数 | group | `industry_median(x, group="industry") -> Series` | group_median | `industry_median(close, industry)` |
| less | 逐元素小于 | logic | `less(x, y) -> Series` | Less | `less(close, open)` |
| log | 自然对数 | math | `log(x) -> Series` | Ln, ln, Log | `log(float_shares * close)` |
| max | 逐元素取大 | math | `max(x, y) -> Series` | Max | `max(ts_mean(turn, 60), 1e-8)` |
| min | 逐元素最小值 | math | `min(x, y) -> Series` | Min | `min(close, open)` |
| multi_resid | 多因子回归当日残差 | time_series | `multi_resid(y, x, d) -> Series` | — | `multi_resid(returns, factor_returns, 60)` |
| neutralize | 分组中性化 | group | `neutralize(x, group="industry") -> Series` | IndNeutralize, GroupNeutralize, Residualize, indneutralize, groupneutralize, residualize | `neutralize(close, industry)` |
| ols_resid | 滚动 OLS 残差 | regression | `ols_resid(y, x, d) -> Series` | Resid, resid | `stddev(ols_resid(returns, index_returns, 60), 60) * sqrt(252)` |
| ols_rsquare | 滚动回归拟合优度 | regression | `ols_rsquare(y, x, d) -> Series` | RSquare_xy | `ols_rsquare(returns, index_returns, 60)` |
| ols_slope | 滚动 OLS 斜率 | regression | `ols_slope(y, x, d) -> Series` | rolling_ols_beta | `ols_slope(returns, index_returns, 252)` |
| peer_median25 | 同行中位数 | statistics | `peer_median25(x) -> Series` | — | `peer_median25(peer_cash_profit_25)` |
| pow | 逐元素幂 | math | `pow(x, a) -> Series（a 可为常数或序列）` | Power, power | `pow(close, 2)` |
| rank | 截面排名 | cross_section | `rank(x) -> Series` | Rank, CsRank, PriceRank, csrank, pricerank | `rank(delay(close, 21) / delay(close, 252) - 1)` |
| resid_std | 窗口内残差标准差 | regression | `resid_std(y, x, d) -> Series` | — | `resid_std(returns, index_returns, 60) * sqrt(252)` |
| scale | 截面绝对值和归一化 | cross_section | `scale(x, a=1.0) -> Series` | Scale | `scale(close)` |
| sigmoid | S 型函数 | math | `sigmoid(x) -> Series` | Sigmoid, sigmoid | `sigmoid(ts_mean(returns, 20) / ts_std(returns, 20))` |
| sign | 符号函数 | math | `sign(x) -> Series` | Sign | `sign(np_yoy)` |
| signed_power | 带符号幂 | math | `signed_power(x, a) -> Series（a 可为常数或序列）` | SignedPower, signedpower | `signed_power(returns, 0.5)` |
| sma | 指定平滑速度的递归均值 | time_series | `sma(x, d, m=1) -> Series` | SMA | `sma(close, 20, 5)` |
| sqrt | 平方根 | math | `sqrt(x) -> Series` | — | `sqrt(252)` |
| ts_argmax | 窗口最大值位置 | time_series | `ts_argmax(x, d) -> Series` | IdxMax, Ts_ArgMax, TsArgmax, idxmax, tsargmax | `ts_argmax(close, 20)` |
| ts_argmin | 窗口最小值位置 | time_series | `ts_argmin(x, d) -> Series` | IdxMin, Ts_ArgMin, TsArgmin, idxmin, tsargmin | `ts_argmin(close, 20)` |
| ts_count | 窗口内有效观测数 | statistics | `ts_count(x, d) -> Series` | count, Ts_Count | `ts_count(close, 5)` |
| ts_kurt | 滚动超额峰度 | statistics | `ts_kurt(x, d) -> Series` | Kurtosis, kurt, kurtosis | `ts_kurt(returns, 60)` |
| ts_mad | 平均绝对偏差 | statistics | `ts_mad(x, d) -> Series` | AVEDEV, avedev | `ts_mad(close, 14)` |
| ts_max | 滚动最大值 | time_series | `ts_max(x, d) -> Series` | Ts_Max | `ts_max(returns, 20)` |
| ts_mean | 滚动均值 | time_series | `ts_mean(x, d) -> Series` | Mean, mean | `ts_mean(turn, 20)` |
| ts_median | 滚动中位数 | statistics | `ts_median(x, d) -> Series` | Median, Ts_Median, median | `ts_median(target_price, 20)` |
| ts_min | 滚动最小值 | time_series | `ts_min(x, d) -> Series` | Ts_Min | `ts_min(close, 5)` |
| ts_product | 滚动连乘 | time_series | `ts_product(x, d) -> Series` | ts_prod, product, prod | `ts_product(close, 5)` |
| ts_quantile | 滚动分位数 | statistics | `ts_quantile(x, d, q=0.5) -> Series` | Quantile, quantile | `ts_quantile(close, 20, 0.2)` |
| ts_rank | 时序分位 | time_series | `ts_rank(x, d) -> Series` | Ts_Rank | `ts_rank(volume, 60)` |
| ts_resi | 时间回归残差 | regression | `ts_resi(x, d) -> Series` | Resi, resi | `ts_resi(close, 20)` |
| ts_rsquare | 时间回归拟合优度 | regression | `ts_rsquare(x, d) -> Series` | Rsquare, rsquare | `ts_rsquare(close, 20)` |
| ts_skew | 滚动偏度 | statistics | `ts_skew(x, d) -> Series` | Skewness, skew, skewness | `ts_skew(returns, 60)` |
| ts_slope | 时间回归斜率 | regression | `ts_slope(x, d) -> Series` | Slope, slope | `ts_slope(close, 20)` |
| ts_std | 滚动标准差 | statistics | `ts_std(x, d, ddof=0) -> Series` | stddev, ts_std_dev, Std, Ts_Std, std | `ts_std(returns, 20) * sqrt(252)` |
| ts_sum | 滚动求和 | time_series | `ts_sum(x, d) -> Series` | Sum, Summation, sum, summation | `ts_sum(volume, 5)` |
| ts_var | 滚动方差 | statistics | `ts_var(x, d, ddof=0) -> Series` | Variance, var, variance | `ts_var(returns, 20)` |
| vector_mean | 同一时点向量均值 | statistics | `vector_mean(x) -> Series` | vec_avg | `vector_mean(eps_est)` |
| vector_std | 同一时点向量总体标准差 | statistics | `vector_std(x) -> Series` | — | `vector_std(eps_est)` |
| winsorize | 截面去极值 | cross_section | `winsorize(x, lower=0.01, upper=0.99) -> Series` | — | `winsorize(ts_mean(abs(returns) / amount, 20))` |
| zscore | 截面标准化 | cross_section | `zscore(x) -> Series` | — | `zscore(close)` |
