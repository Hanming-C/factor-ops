# 算子清单（自动生成，勿手改）

| 算子 | 中文名 | 分类 | 签名 | 状态 | 版本 |
|---|---|---|---|---|---|
| abs | 绝对值 | math | `abs(x) -> Series` | tested | 1.0.0 |
| avg | 期初期末均值 | time_series | `avg(x, n) -> Series` | tested | 1.0.0 |
| correlation | 滚动相关系数 | statistics | `correlation(x, y, d) -> Series` | tested | 1.0.0 |
| delay | 时间滞后 | time_series | `delay(x, d) -> Series` | tested | 1.0.0 |
| delta | 滞后差分 | time_series | `delta(x, d) -> Series` | tested | 1.0.0 |
| group_rank | 组内排名 | group | `group_rank(x, group="industry") -> Series` | tested | 1.0.0 |
| industry_mean | 行业均值 | group | `industry_mean(x, group="industry") -> Series` | tested | 1.0.0 |
| industry_median | 行业中位数 | group | `industry_median(x, group="industry") -> Series` | tested | 1.0.0 |
| log | 自然对数 | math | `log(x) -> Series` | tested | 1.0.0 |
| max | 逐元素取大 | math | `max(x, y) -> Series` | tested | 1.0.0 |
| min | 逐元素最小值 | math | `min(x, y) -> Series` | tested | 1.0.0 |
| multi_resid | 多因子回归当日残差 | time_series | `multi_resid(y, x, d) -> Series` | tested | 1.0.0 |
| neutralize | 分组中性化 | group | `neutralize(x, group="industry") -> Series` | tested | 1.0.0 |
| ols_resid | 滚动 OLS 残差 | regression | `ols_resid(y, x, d) -> Series` | tested | 1.0.0 |
| ols_slope | 滚动 OLS 斜率 | regression | `ols_slope(y, x, d) -> Series` | tested | 1.0.0 |
| peer_median25 | 同行中位数 | statistics | `peer_median25(x) -> Series` | tested | 1.0.0 |
| rank | 截面排名 | cross_section | `rank(x) -> Series` | tested | 1.0.0 |
| resid_std | 窗口内残差标准差 | regression | `resid_std(y, x, d) -> Series` | tested | 1.0.0 |
| sign | 符号函数 | math | `sign(x) -> Series` | tested | 1.0.0 |
| sqrt | 平方根 | math | `sqrt(x) -> Series` | tested | 1.0.0 |
| ts_count | 窗口内有效观测数 | statistics | `ts_count(x, d) -> Series` | tested | 1.0.0 |
| ts_max | 滚动最大值 | time_series | `ts_max(x, d) -> Series` | tested | 1.0.0 |
| ts_mean | 滚动均值 | time_series | `ts_mean(x, d) -> Series` | tested | 1.0.0 |
| ts_median | 滚动中位数 | statistics | `ts_median(x, d) -> Series` | tested | 1.0.0 |
| ts_min | 滚动最小值 | time_series | `ts_min(x, d) -> Series` | tested | 1.0.0 |
| ts_rank | 时序分位 | time_series | `ts_rank(x, d) -> Series` | tested | 1.0.0 |
| ts_std | 滚动标准差 | statistics | `ts_std(x, d, ddof=0) -> Series` | tested | 1.0.0 |
| ts_sum | 滚动求和 | time_series | `ts_sum(x, d) -> Series` | tested | 1.0.0 |
| vector_mean | 同一时点向量均值 | statistics | `vector_mean(x) -> Series` | tested | 1.0.0 |
| vector_std | 同一时点向量总体标准差 | statistics | `vector_std(x) -> Series` | tested | 1.0.0 |
| winsorize | 截面去极值 | cross_section | `winsorize(x, lower=0.01, upper=0.99) -> Series` | tested | 1.0.0 |
| zscore | 截面标准化 | cross_section | `zscore(x) -> Series` | tested | 1.0.0 |
