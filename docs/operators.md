# 算子清单（自动生成，勿手改）

| 算子 | 中文名 | 分类 | 签名 | 状态 | 版本 |
|---|---|---|---|---|---|
| abs | 绝对值 | math | `abs(x) -> Series` | tested | 1.0.0 |
| correlation | 滚动相关系数 | statistics | `correlation(x, y, d) -> Series` | tested | 1.0.0 |
| delay | 时间滞后 | time_series | `delay(x, d) -> Series` | tested | 1.0.0 |
| log | 自然对数 | math | `log(x) -> Series` | tested | 1.0.0 |
| max | 逐元素取大 | math | `max(x, y) -> Series` | tested | 1.0.0 |
| ols_resid | 滚动 OLS 残差 | regression | `ols_resid(y, x, d) -> Series` | tested | 1.0.0 |
| ols_slope | 滚动 OLS 斜率 | regression | `ols_slope(y, x, d) -> Series` | tested | 1.0.0 |
| rank | 截面排名 | cross_section | `rank(x) -> Series` | tested | 1.0.0 |
| resid_std | 窗口内残差标准差 | regression | `resid_std(y, x, d) -> Series` | tested | 1.0.0 |
| sqrt | 平方根 | math | `sqrt(x) -> Series` | tested | 1.0.0 |
| ts_max | 滚动最大值 | time_series | `ts_max(x, d) -> Series` | tested | 1.0.0 |
| ts_mean | 滚动均值 | time_series | `ts_mean(x, d) -> Series` | tested | 1.0.0 |
| ts_median | 滚动中位数 | statistics | `ts_median(x, d) -> Series` | tested | 1.0.0 |
| ts_std | 滚动标准差 | statistics | `ts_std(x, d, ddof=0) -> Series` | tested | 1.0.0 |
| zscore | 截面标准化 | cross_section | `zscore(x) -> Series` | tested | 1.0.0 |
