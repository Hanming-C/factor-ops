# 技术指标 → 基础算子展开（自动生成）

共 51 个指标定义，面板 1280 行（320 个交易日 × 4 只，固定种子 42，合成数据）。

状态：口径待确认（不自动展开） 1；展开并在合成面板算出值 50

展开成功只说明「用现有算子能写出这个指标并在面板上算出值」，不代表指标有效。

| 指标 | 中文名 | 家族 | 参数 | 展开表达式 | 状态 | 面板有效行 |
|---|---|---|---|---|---|---:|
| `ADX` | 平均动向指数 | 趋势 | n=14 | `ts_mean(abs((ts_sum(if_else((delay(low, 1) - low) > 0, if_else((delay(low, 1) - low) > (high - delay(high, 1)), (delay(low, 1) - low), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14)) - (ts_sum(if_else((high - delay(high, 1)) > 0, if_else((high - delay(high, 1)) > (delay(low, 1) - low), (high - delay(high, 1)), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14))) / ((ts_sum(if_else((delay(low, 1) - low) > 0, if_else((delay(low, 1) - low) > (high - delay(high, 1)), (delay(low, 1) - low), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14)) + (ts_sum(if_else((high - delay(high, 1)) > 0, if_else((high - delay(high, 1)) > (delay(low, 1) - low), (high - delay(high, 1)), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14))) * 100, 14)` | 展开并在合成面板算出值 | 1172 |
| `ADXR` | 动向评估指数 | 趋势 | n=14 | `((ts_mean(abs((ts_sum(if_else((delay(low, 1) - low) > 0, if_else((delay(low, 1) - low) > (high - delay(high, 1)), (delay(low, 1) - low), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14)) - (ts_sum(if_else((high - delay(high, 1)) > 0, if_else((high - delay(high, 1)) > (delay(low, 1) - low), (high - delay(high, 1)), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14))) / ((ts_sum(if_else((delay(low, 1) - low) > 0, if_else((delay(low, 1) - low) > (high - delay(high, 1)), (delay(low, 1) - low), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14)) + (ts_sum(if_else((high - delay(high, 1)) > 0, if_else((high - delay(high, 1)) > (delay(low, 1) - low), (high - delay(high, 1)), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14))) * 100, 14)) + delay((ts_mean(abs((ts_sum(if_else((delay(low, 1) - low) > 0, if_else((delay(low, 1) - low) > (high - delay(high, 1)), (delay(low, 1) - low), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14)) - (ts_sum(if_else((high - delay(high, 1)) > 0, if_else((high - delay(high, 1)) > (delay(low, 1) - low), (high - delay(high, 1)), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14))) / ((ts_sum(if_else((delay(low, 1) - low) > 0, if_else((delay(low, 1) - low) > (high - delay(high, 1)), (delay(low, 1) - low), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14)) + (ts_sum(if_else((high - delay(high, 1)) > 0, if_else((high - delay(high, 1)) > (delay(low, 1) - low), (high - delay(high, 1)), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14))) * 100, 14)), 14)) / 2` | 展开并在合成面板算出值 | 1116 |
| `AR` | 人气指标 | 情绪 | n=26 | `ts_sum(high - open, 26) / ts_sum(open - low, 26) * 100` | 展开并在合成面板算出值 | 1180 |
| `ATR` | 平均真实波幅 | 波动 | n=14, m=6 | `ts_mean(max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1))), 14)` | 展开并在合成面板算出值 | 1224 |
| `AroonDown` | Aroon 下降指标 | 趋势 | n=25 | `(25 - ts_argmin(low, 25)) / 25 * 100` | 展开并在合成面板算出值 | 1184 |
| `AroonUp` | Aroon 上升指标 | 趋势 | n=25 | `(25 - ts_argmax(high, 25)) / 25 * 100` | 展开并在合成面板算出值 | 1184 |
| `BBI` | 多空指数 | 趋势 | a=3, b=6, c=12, d=24 | `(ts_mean(close, 3) + ts_mean(close, 6) + ts_mean(close, 12) + ts_mean(close, 24)) / 4` | 展开并在合成面板算出值 | 1188 |
| `BIAS` | 乖离率 | 偏离 | n=6 | `(close - ts_mean(close, 6)) / ts_mean(close, 6) * 100` | 展开并在合成面板算出值 | 1260 |
| `BOLL_DN` | 布林带下轨 | 通道 | n=20, k=2 | `ts_mean(close, 20) - 2 * ts_std(close, 20)` | 展开并在合成面板算出值 | 1204 |
| `BOLL_MID` | 布林带中轨 | 通道 | n=20 | `ts_mean(close, 20)` | 展开并在合成面板算出值 | 1204 |
| `BOLL_UP` | 布林带上轨 | 通道 | n=20, k=2 | `ts_mean(close, 20) + 2 * ts_std(close, 20)` | 展开并在合成面板算出值 | 1204 |
| `BR` | 意愿指标 | 情绪 | n=26 | `ts_sum(max(close - delay(close, 1), 0), 26) / ts_sum(max(delay(close, 1) - close, 0), 26) * 100` | 展开并在合成面板算出值 | 1176 |
| `BearPower` | 空头力道 | 趋势 | n=13 | `low - ema(close, 13)` | 展开并在合成面板算出值 | 1280 |
| `BullPower` | 多头力道 | 趋势 | n=13 | `high - ema(close, 13)` | 展开并在合成面板算出值 | 1280 |
| `CCI` | 商品通道指标 | 超买超卖 | n=14 | `(((high + low + close) / 3) - ts_mean(((high + low + close) / 3), 14)) / (0.015 * ts_mad(((high + low + close) / 3), 14))` | 展开并在合成面板算出值 | 1228 |
| `CR` | 中间意愿指标 | 情绪 | n=26 | `ts_sum(max(high - delay(((high + low) / 2), 1), 0), 26) / ts_sum(max(delay(((high + low) / 2), 1) - low, 0), 26) * 100` | 展开并在合成面板算出值 | 1176 |
| `CumulativeRange` | 累积区间位置 | 位置 | n=20 | `(close - ts_min(low, 20)) / (ts_max(high, 20) - ts_min(low, 20))` | 展开并在合成面板算出值 | 1204 |
| `DFMA_DIF` | 平行线差 DIF | 趋势 | a=10, b=50 | `ts_mean(close, 10) - ts_mean(close, 50)` | 展开并在合成面板算出值 | 1084 |
| `DFMA_DIFMA` | 平行线差 DEA | 趋势 | a=10, b=50, m=10 | `ts_mean(ts_mean(close, 10) - ts_mean(close, 50), 10)` | 展开并在合成面板算出值 | 1048 |
| `DPO` | 区间震荡线 | 趋势 | n=20, shift=11 | `close - delay(ts_mean(close, 20), 11)` | 展开并在合成面板算出值 | 1160 |
| `EMV` | 简易波动指标 | 量价 | n=14 | `ts_mean((((high + low) / 2) - delay(((high + low) / 2), 1)) * (high - low) / volume, 14)` | 展开并在合成面板算出值 | 1224 |
| `KTN_DN` | 肯特纳通道下轨 | 通道 | n=20, k=2 | `ts_mean(close, 20) - 2 * ts_mean(max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1))), 20)` | 展开并在合成面板算出值 | 1200 |
| `KTN_MID` | 肯特纳通道中轨 | 通道 | n=20 | `ts_mean(close, 20)` | 展开并在合成面板算出值 | 1204 |
| `KTN_UP` | 肯特纳通道上轨 | 通道 | n=20, k=2 | `ts_mean(close, 20) + 2 * ts_mean(max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1))), 20)` | 展开并在合成面板算出值 | 1200 |
| `MADPO` | 区间震荡线均线 | 趋势 | n=20, shift=11, m=6 | `ts_mean(close - delay(ts_mean(close, 20), 11), 6)` | 展开并在合成面板算出值 | 1140 |
| `MAEMV` | EMV 均线 | 量价 | n=14, m=9 | `ts_mean((((high + low) / 2) - delay(((high + low) / 2), 1)) * (high - low) / volume, 9)` | 展开并在合成面板算出值 | 1244 |
| `MAROC` | 变动率均线 | 趋势 | n=12, m=6 | `ts_mean((close - delay(close, 12)) / delay(close, 12) * 100, 6)` | 展开并在合成面板算出值 | 1212 |
| `MASS` | 梅斯线 | 趋势 | n=9, m=25 | `ts_sum(ema(high - low, 9) / ema(ema(high - low, 9), 9), 25)` | 展开并在合成面板算出值 | 1184 |
| `MA_MASS` | 梅斯线均线 | 趋势 | n=9, m=25, k=6 | `ts_mean(ts_sum(ema(high - low, 9) / ema(ema(high - low, 9), 9), 25), 6)` | 展开并在合成面板算出值 | 1164 |
| `MDI` | 下降动向线 | 趋势 | n=14 | `ts_sum(if_else((delay(low, 1) - low) > 0, if_else((delay(low, 1) - low) > (high - delay(high, 1)), (delay(low, 1) - low), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14)` | 展开并在合成面板算出值 | 1224 |
| `MFI` | 资金流量指标 | 量能 | n=14 | `ts_sum(if_else(close > delay(close, 1), ((high + low + close) / 3) * volume, 0), 14) / ts_sum(if_else(close < delay(close, 1), ((high + low + close) / 3) * volume, 0), 14) * 100` | 展开并在合成面板算出值 | 1224 |
| `MTM` | 动量 | 趋势 | n=12 | `close - delay(close, 12)` | 展开并在合成面板算出值 | 1232 |
| `MTMMA` | 动量均线 | 趋势 | n=12, m=6 | `ts_mean(close - delay(close, 12), 6)` | 展开并在合成面板算出值 | 1212 |
| `MoneyFlow` | 资金流量（口径待确认） | 量能 | n=20 | `ts_sum((vwap - delay(vwap, 1)) * volume, 20)` | 口径待确认（不自动展开） | — |
| `OBV` | 能量潮 | 量能 | — | `cum_sum(if_else(close > delay(close, 1), volume, if_else(close < delay(close, 1), 0 - volume, 0)))` | 展开并在合成面板算出值 | 1280 |
| `PDI` | 上升动向线 | 趋势 | n=14 | `ts_sum(if_else((high - delay(high, 1)) > 0, if_else((high - delay(high, 1)) > (delay(low, 1) - low), (high - delay(high, 1)), 0), 0), 14) * 100 / ts_sum((max(max(high - low, abs(high - delay(close, 1))), abs(low - delay(close, 1)))), 14)` | 展开并在合成面板算出值 | 1224 |
| `PSY` | 心理线 | 情绪 | n=12 | `ts_sum(greater(close, delay(close, 1)), 12) / 12 * 100` | 展开并在合成面板算出值 | 1232 |
| `PSYMA` | 心理线均线 | 情绪 | n=12, m=6 | `ts_mean(ts_sum(greater(close, delay(close, 1)), 12) / 12 * 100, 6)` | 展开并在合成面板算出值 | 1212 |
| `ROC` | 变动率 | 趋势 | n=12 | `(close - delay(close, 12)) / delay(close, 12) * 100` | 展开并在合成面板算出值 | 1232 |
| `RSI` | 相对强弱指标 | 超买超卖 | n=14 | `sma(max(close - delay(close, 1), 0), 14, 1) / sma(abs(close - delay(close, 1)), 14, 1) * 100` | 展开并在合成面板算出值 | 1276 |
| `STD_TDX` | 通达信标准差 | 波动 | n=10 | `ts_std(close, 10, 1)` | 展开并在合成面板算出值 | 1244 |
| `TAQ_DN` | 唐安奇通道下轨 | 通道 | n=20 | `ts_min(low, 20)` | 展开并在合成面板算出值 | 1204 |
| `TAQ_MID` | 唐安奇通道中轨 | 通道 | n=20 | `(ts_max(high, 20) + ts_min(low, 20)) / 2` | 展开并在合成面板算出值 | 1204 |
| `TAQ_UP` | 唐安奇通道上轨 | 通道 | n=20 | `ts_max(high, 20)` | 展开并在合成面板算出值 | 1204 |
| `TRIX` | 三重指数平滑均线 | 趋势 | n=12 | `(ema(ema(ema(close, 12), 12), 12)) - delay((ema(ema(ema(close, 12), 12), 12)), 1)` | 展开并在合成面板算出值 | 1276 |
| `TRMA` | TRIX 的移动平均 | 趋势 | n=12, m=20 | `ts_mean((ema(ema(ema(close, 12), 12), 12)) - delay((ema(ema(ema(close, 12), 12), 12)), 1), 20)` | 展开并在合成面板算出值 | 1200 |
| `VOSC` | 成交量震荡指标 | 量能 | a=12, b=26 | `(ts_mean(volume, 12) - ts_mean(volume, 26)) / ts_mean(volume, 12) * 100` | 展开并在合成面板算出值 | 1180 |
| `VPT` | 量价趋势 | 量能 | — | `cum_sum(volume * (close - delay(close, 1)) / delay(close, 1))` | 展开并在合成面板算出值 | 1280 |
| `VR` | 容量比率 | 量能 | n=26 | `ts_sum(if_else(close > delay(close, 1), volume, 0), 26) / ts_sum(if_else(close < delay(close, 1), volume, 0), 26) * 100` | 展开并在合成面板算出值 | 1176 |
| `WR` | 威廉指标 | 超买超卖 | n=10 | `(ts_max(high, 10) - close) / (ts_max(high, 10) - ts_min(low, 10)) * 100` | 展开并在合成面板算出值 | 1244 |
| `WVAD` | 威廉变异离散量 | 量能 | n=24 | `ts_sum((close - open) / (high - low) * volume, 24)` | 展开并在合成面板算出值 | 1188 |

## 与字典缺口清单对照

字典里归为技术指标的名字 51 个、涉及 99 条因子；本表已铺开 50 个。

**已铺开**：`ADX`、`ADXR`、`AR`、`ATR`、`AroonDown`、`AroonUp`、`BBI`、`BIAS`、`BOLL_DN`、`BOLL_MID`、`BOLL_UP`、`BR`、`BearPower`、`BullPower`、`CCI`、`CR`、`CumulativeRange`、`DFMA_DIF`、`DFMA_DIFMA`、`DPO`、`EMV`、`KTN_DN`、`KTN_MID`、`KTN_UP`、`MADPO`、`MAEMV`、`MAROC`、`MASS`、`MA_MASS`、`MDI`、`MFI`、`MTM`、`MTMMA`、`OBV`、`PDI`、`PSY`、`PSYMA`、`ROC`、`RSI`、`STD_TDX`、`TAQ_DN`、`TAQ_MID`、`TAQ_UP`、`TRIX`、`TRMA`、`VOSC`、`VPT`、`VR`、`WR`、`WVAD`

**还没铺开**：`MoneyFlow`（1 条）

> `ATR`：真实波幅取三者最大：当日振幅、向上跳空、向下跳空，再取滚动均值。滚动均值也可换 sma(tr, n, 1)，两种平滑口径不同，用时写明。

> `AroonUp`：位置口径按本库 ts_argmax：0 = 当日创窗口新高，故当日新高时取 100。用别的平台数据前先核对它的位置方向。

> `BOLL_UP`：标准差口径 ddof=0（与 ts_std 默认一致）；换 ddof=1 上下轨会整体外扩。

> `CCI`：分母是 0.015×平均绝对偏差；AVEDEV 必须用 ts_mad，不能用滚动均值的再平均。

> `CumulativeRange`：原字典只给名字没给窗口，这里按常见 20 日给出，接库前需回原文确认。

> `DPO`：位移默认 n/2+1（n=20 即 11），换 n 要同步换位移，否则数值含义变了。

> `MoneyFlow`：字典里写作 MoneyFlow($close,$volume,$vwap,20)，但原文没说明是「量×价差」还是「买卖方向拆分的资金流」；两种口径数值不同，确认前不参与自动展开。

> `OBV`：存量型：从面板首日起累计，起点不同数值不可直接比较。

> `PDI`：两个条件用嵌套 if_else 表示「同时成立」；比较结果本身是 1/0，也可以写成乘积。

> `PSY`：几天里上涨天数占比；条件是逐行比较，缺失行计 0 不参与，不改变分母（分母固定为 n）。

> `RSI`：通达信用 alpha=1/n 的递归平滑（sma），不是简单均值；分母为 0 时结果缺失。

> `STD_TDX`：通达信 STD 是样本标准差，必须显式 ddof=1；与 ts_std 默认的 ddof=0 差 √(n/(n−1))。

> `TRIX`：先做三次指数平滑再求单日变化率；经典定义乘 100，倍数只影响尺度，用时写明。

> `VR`：平盘日的量按经典定义也算进分母一半，这里按「不计」处理，用时写明口径。

> `WVAD`：当日 high=low 时分母为 0，结果为缺失而不是 0。
