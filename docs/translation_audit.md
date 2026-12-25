# 翻译审计：改动记录与错译风险（自动生成）

字典 `/Users/hanmingcui/Desktop/quant_research/site/factor-db/data/dictionary.csv`，共 1141 条；审计对象为**编译通过**的 1043 条。

判据来自翻译器自己的改动记录（`translate()` 逐步申报），所以三类是分开的：

- **结构等价（自动通过）**：符号、期间、字段、四则函数、指标展开、别名——同一个意思换写法；
- **需复核**：三元、逻辑、百分号、Rank 窗口、模糊窗口、中文写法——依赖原文口径或前提；
- **疑似错译**：扣除已申报改动后，算子账或数字账**仍有差异**。

| 结论 | 条数 |
|---|---:|
| 结构等价 | 843 |
| 需复核 | 126 |
| 无改动 | 74 |

## 需复核的语义规则（命中条数）

| 规则 | 条数 | 判据 |
|---|---:|---|
| rank_window | 77 | Rank 第二参数：1 当截面、≥2 当时序（依据国泰君安表 6 与 Qlib） |
| window_round | 29 | 模糊小数窗口取整：WorldQuant 公开公式的扰动量 |
| ternary | 11 | 三元 a?b:c → if_else：操作数边界与右结合要对着原文核 |
| chinese | 9 | 中文写法：字段名映射与尾部从句截断 |
| logical | 2 | || / && → max / min：假定两侧是 0/1 判定值 |
| percent | 1 | 百分号 n% → (n/100)：假定作者要的是小数口径 |

## 全部被用到的转写步骤（命中条数）

| 步骤 | 条数 |
|---|---:|
| 符号与 $ 前缀归一 | 867 |
| 别名与大小写归一 | 817 |
| 技术指标展开成基础算子组合 | 94 |
| Rank(x,1)→截面、Rank(x,n≥2)→时序 | 77 |
| 平台字段归一（大写字段名 / ADVn / IndClass.x / 同义名） | 67 |
| 模糊小数窗口取整 | 29 |
| 期间单位换算（M→21 天，Y→252 天，D→1 天） | 17 |
| 三元 a?b:c → if_else(a,b,c) | 11 |
| 幂号 a^b → pow(a,b) | 11 |
| 中文写法（字段名 / N 日平均换手率 / 尾部说明从句） | 9 |
| 逻辑写法 || / && → max / min | 2 |
| 四则运算的函数写法 → 运算符 | 2 |
| 百分号 n% → (n/100) | 1 |

## 需复核（126 条）

| 因子 | 语义规则 | 原文 | 翻译后 |
|---|---|---|---|
| `HM:WorldQuant Alpha#27` | ternary | `((0.5 < rank((sum(correlation(rank(volume), rank(vwap), 6), 2) / 2.0))` | `(if_else((0.5 < rank((ts_sum(correlation(rank(volume), rank(vwap), 6),` |
| `HM:WorldQuant Alpha#59` | window_round | `(-1 * Ts_Rank(decay_linear(correlation(IndNeutralize(((vwap * 0.728317` | `-1 * ts_rank(decay_linear(correlation(neutralize(vwap * 0.728317 + vwa` |
| `HM:WorldQuant Alpha#69` | window_round | `((rank(ts_max(delta(IndNeutralize(vwap, IndClass.industry), 2.72412), ` | `pow(rank(ts_max(delta(neutralize(vwap, industry), 3), 5)), ts_rank(cor` |
| `HM:WorldQuant Alpha#81` | window_round | `((rank(Log(product(rank((rank(correlation(vwap, sum(adv10, 49.6054), 8` | `(rank(log(product(rank(pow(rank(correlation(vwap, ts_sum(ts_mean(amoun` |
| `HM:WorldQuant Alpha#88` | window_round | `min(rank(decay_linear(((rank(open) + rank(low)) - (rank(high) + rank(c` | `min(rank(decay_linear(rank(open) + rank(low) - (rank(high) + rank(clos` |
| `HM:WorldQuant Alpha#24` | logical, ternary | `((((delta((sum(close, 100) / 100), 100) / delay(close, 100)) < 0.05) /` | `(if_else((max(((delta((ts_sum(close, 100) / 100), 100) / delay(close, ` |
| `HM:WorldQuant Alpha#74` | window_round | `((rank(correlation(close, sum(adv30, 37.4843), 15.1365)) < rank(correl` | `(rank(correlation(close, ts_sum(ts_mean(amount, 30), 37), 15)) < rank(` |
| `HM:WorldQuant Alpha#84` | window_round | `SignedPower(Ts_Rank((vwap - ts_max(vwap, 15.3217)), 20.7127), delta(cl` | `signedpower(ts_rank(vwap - ts_max(vwap, 15), 21), delta(close, 5))` |
| `HM:WorldQuant Alpha#62` | window_round | `((rank(correlation(vwap, sum(adv20, 22.4101), 9.91009)) < rank(((rank(` | `(rank(correlation(vwap, ts_sum(ts_mean(amount, 20), 22), 10)) < rank(r` |
| `HM:WorldQuant Alpha#80` | window_round | `((rank(Sign(delta(IndNeutralize(((open * 0.868128) + (high * (1 - 0.86` | `pow(rank(sign(delta(neutralize(open * 0.868128 + high * (1 - 0.868128)` |
| `HM:WorldQuant Alpha#23` | ternary | `(((sum(high, 20) / 20) < high) ? (-1 * delta(high, 2)) : 0)` | `(if_else(((ts_sum(high, 20) / 20) < high),(-1 * delta(high, 2)),0))` |
| `HM:WorldQuant Alpha#1` | ternary | `(rank(Ts_ArgMax(SignedPower(((returns < 0) ? stddev(returns, 20) : clo` | `(rank(ts_argmax(signedpower((if_else((returns < 0),stddev(returns, 20)` |
| `HM:WorldQuant Alpha#7` | ternary | `((adv20 < volume) ? ((-1 * ts_rank(abs(delta(close, 7)), 60)) * sign(d` | `(if_else((ts_mean(amount, 20) < volume),((-1 * ts_rank(abs(delta(close` |
| `HM:WorldQuant Alpha#9` | ternary | `((0 < ts_min(delta(close, 1), 5)) ? delta(close, 1) : ((ts_max(delta(c` | `(if_else((0 < ts_min(delta(close, 1), 5)),delta(close, 1),(if_else((ts` |
| `HM:WorldQuant Alpha#10` | ternary | `rank(((0 < ts_min(delta(close, 1), 4)) ? delta(close, 1) : ((ts_max(de` | `rank((if_else((0 < ts_min(delta(close, 1), 4)),delta(close, 1),(if_els` |
| `HM:WorldQuant Alpha#21` | logical, ternary | `((((sum(close, 8) / 8) + stddev(close, 8)) < (sum(close, 2) / 2)) ? (-` | `(if_else((((ts_sum(close, 8) / 8) + stddev(close, 8)) < (ts_sum(close,` |
| `HM:WorldQuant Alpha#46` | ternary | `((0.25 < (((delay(close, 20) - delay(close, 10)) / 10) - ((delay(close` | `(if_else((0.25 < (((delay(close, 20) - delay(close, 10)) / 10) - ((del` |
| `HM:WorldQuant Alpha#49` | ternary | `(((((delay(close, 20) - delay(close, 10)) / 10) - ((delay(close, 10) -` | `(if_else(((((delay(close, 20) - delay(close, 10)) / 10) - ((delay(clos` |
| `HM:WorldQuant Alpha#51` | ternary | `(((((delay(close, 20) - delay(close, 10)) / 10) - ((delay(close, 10) -` | `(if_else(((((delay(close, 20) - delay(close, 10)) / 10) - ((delay(clos` |
| `HM:WorldQuant Alpha#61` | window_round | `(rank((vwap - ts_min(vwap, 16.1219))) < rank(correlation(vwap, adv180,` | `rank(vwap - ts_min(vwap, 16)) < rank(correlation(vwap, ts_mean(amount,` |
| `HM:WorldQuant Alpha#63` | window_round | `((rank(decay_linear(delta(IndNeutralize(close, IndClass.industry), 2.2` | `(rank(decay_linear(delta(neutralize(close, industry), 2), 8)) - rank(d` |
| `HM:WorldQuant Alpha#64` | window_round | `((rank(correlation(sum(((open * 0.178404) + (low * (1 - 0.178404))), 1` | `(rank(correlation(ts_sum(open * 0.178404 + low * (1 - 0.178404), 13), ` |
| `HM:WorldQuant Alpha#65` | window_round | `((rank(correlation(((open * 0.00817205) + (vwap * (1 - 0.00817205))), ` | `(rank(correlation(open * 0.00817205 + vwap * (1 - 0.00817205), ts_sum(` |
| `HM:WorldQuant Alpha#66` | window_round | `((rank(decay_linear(delta(vwap, 3.51013), 7.23052)) + Ts_Rank(decay_li` | `(rank(decay_linear(delta(vwap, 4), 7)) + ts_rank(decay_linear((low * 0` |
| `HM:WorldQuant Alpha#68` | window_round | `((Ts_Rank(correlation(rank(high), rank(adv15), 8.91644), 13.9333) < ra` | `(ts_rank(correlation(rank(high), rank(ts_mean(amount, 15)), 9), 14) < ` |
| `HM:WorldQuant Alpha#70` | window_round | `((rank(delta(vwap, 1.29456))^Ts_Rank(correlation(IndNeutralize(close, ` | `pow(rank(delta(vwap, 1)), ts_rank(correlation(neutralize(close, indust` |
| `HM:WorldQuant Alpha#72` | window_round | `(rank(decay_linear(correlation(((high + low) / 2), adv40, 8.93345), 10` | `rank(decay_linear(correlation((high + low) / 2, ts_mean(amount, 40), 9` |
| `HM:WorldQuant Alpha#75` | window_round | `(rank(correlation(vwap, volume, 4.24304)) < rank(correlation(rank(low)` | `rank(correlation(vwap, volume, 4)) < rank(correlation(rank(low), rank(` |
| `HM:WorldQuant Alpha#77` | window_round | `min(rank(decay_linear(((((high + low) / 2) + high) - (vwap + high)), 2` | `min(rank(decay_linear((high + low) / 2 + high - (vwap + high), 20)), r` |
| `HM:WorldQuant Alpha#78` | window_round | `(rank(correlation(sum(((low * 0.352233) + (vwap * (1 - 0.352233))), 19` | `pow(rank(correlation(ts_sum(low * 0.352233 + vwap * (1 - 0.352233), 20` |
| `HM:WorldQuant Alpha#85` | window_round | `(rank(correlation(((high * 0.876703) + (close * (1 - 0.876703))), adv3` | `pow(rank(correlation(high * 0.876703 + close * (1 - 0.876703), ts_mean` |
| `HM:WorldQuant Alpha#87` | window_round | `(max(rank(decay_linear(delta(((close * 0.369701) + (vwap * (1 - 0.3697` | `max(rank(decay_linear(delta(close * 0.369701 + vwap * (1 - 0.369701), ` |
| `HM:WorldQuant Alpha#89` | window_round | `(Ts_Rank(decay_linear(correlation(((low * 0.967285) + (low * (1 - 0.96` | `ts_rank(decay_linear(correlation(low * 0.967285 + low * (1 - 0.967285)` |
| `HM:WorldQuant Alpha#91` | window_round | `((Ts_Rank(decay_linear(decay_linear(correlation(IndNeutralize(close, I` | `(ts_rank(decay_linear(decay_linear(correlation(neutralize(close, indus` |
| `HM:WorldQuant Alpha#92` | window_round | `min(Ts_Rank(decay_linear(((((high + low) / 2) + close) < (low + open))` | `min(ts_rank(decay_linear((high + low) / 2 + close < low + open, 15), 1` |
| `HM:WorldQuant Alpha#93` | window_round | `(Ts_Rank(decay_linear(correlation(IndNeutralize(vwap, IndClass.industr` | `ts_rank(decay_linear(correlation(neutralize(vwap, industry), ts_mean(a` |
| `HM:WorldQuant Alpha#94` | window_round | `((rank((vwap - ts_min(vwap, 11.5783)))^Ts_Rank(correlation(Ts_Rank(vwa` | `pow(rank(vwap - ts_min(vwap, 12)), ts_rank(correlation(ts_rank(vwap, 2` |
| `HM:WorldQuant Alpha#95` | window_round | `(rank((open - ts_min(open, 12.4105))) < Ts_Rank((rank(correlation(sum(` | `rank(open - ts_min(open, 12)) < ts_rank(pow(rank(correlation(ts_sum((h` |
| `HM:WorldQuant Alpha#98` | window_round | `(rank(decay_linear(correlation(vwap, sum(adv5, 26.4719), 4.58418), 7.1` | `rank(decay_linear(correlation(vwap, ts_sum(ts_mean(amount, 5), 26), 5)` |
| `HM:WorldQuant Alpha#99` | window_round | `((rank(correlation(sum(((high + low) / 2), 19.8975), sum(adv60, 19.897` | `(rank(correlation(ts_sum((high + low) / 2, 20), ts_sum(ts_mean(amount,` |
| `HM:国泰君安191 Alpha#001` | rank_window | `Rank(-1*Corr(Rank(Delta(Log($volume+1),1),6), Rank(($close-$open)/$ope` | `rank(-1 * correlation(ts_rank(delta(log(volume + 1), 1), 6), ts_rank((` |
| `HM:国泰君安191 Alpha#005` | rank_window | `-1*Max(Corr(Rank($volume,5), Rank($high,5), 5), 3)` | `-1 * max(correlation(ts_rank(volume, 5), ts_rank(high, 5), 5), 3)` |
| `HM:国泰君安191 Alpha#006` | rank_window | `-1*Rank(Sign(Delta($open*0.85+$high*0.15, 4)), 1)` | `-1 * rank(sign(delta(open * 0.85 + high * 0.15, 4)))` |
| `HM:国泰君安191 Alpha#007` | rank_window | `(Rank(Max($vwap-$close,3),1)+Rank(Min($vwap-$close,3),1))*Rank(Delta($` | `(rank(max(vwap - close, 3)) + rank(min(vwap - close, 3))) * rank(delta` |
| `HM:国泰君安191 Alpha#008` | rank_window | `-1*Rank(Delta((($high+$low)/2)*0.2+$vwap*0.8, 4), 1)` | `-1 * rank(delta((high + low) / 2 * 0.2 + vwap * 0.8, 4))` |
| `HM:国泰君安191 Alpha#010` | rank_window | `Rank(Max(Power(If($close/Ref($close,1)-1<0, Std($close/Ref($close,1)-1` | `rank(max(power(If(close / delay(close, 1) - 1 < 0, ts_std(close / dela` |
| `HM:国泰君安191 Alpha#012` | rank_window | `Rank($open-Sum($vwap,10)/10,1)*(-1*Rank(Abs($close-$vwap),1))` | `rank(open - ts_sum(vwap, 10) / 10) * (-1 * rank(abs(close - vwap)))` |
| `HM:国泰君安191 Alpha#016` | rank_window | `-1*Max(Rank(Corr(Rank($volume,1), Rank($vwap,1), 5), 1), 5)` | `-1 * max(rank(correlation(rank(volume), rank(vwap), 5)), 5)` |
| `HM:国泰君安191 Alpha#017` | rank_window | `Sign(Rank($vwap-Max($vwap,15),1))*Power(Abs(Rank($vwap-Max($vwap,15),1` | `sign(rank(vwap - max(vwap, 15))) * power(abs(rank(vwap - max(vwap, 15)` |
| `HM:国泰君安191 Alpha#025` | rank_window | `(-1*Rank(Delta($close,7)*(1-Rank(WMA($volume/Mean($volume,20),9),1)),1` | `-1 * rank(delta(close, 7) * (1 - rank(wma(volume / ts_mean(volume, 20)` |
| `HM:国泰君安191 Alpha#032` | rank_window | `-1*Corr($high, Rank($volume,1), 5)` | `-1 * correlation(high, rank(volume), 5)` |
| `HM:国泰君安191 Alpha#036` | rank_window | `Rank(Corr($close,$volume,15),1)*Rank(Delta($close,5),1)` | `rank(correlation(close, volume, 15)) * rank(delta(close, 5))` |
| `HM:国泰君安191 Alpha#037` | rank_window | `-1*Rank(Delta($open,1),1)` | `-1 * rank(delta(open, 1))` |
| `HM:国泰君安191 Alpha#039` | rank_window | `Delta($close,7)*(1-Rank(WMA($volume/Mean($volume,20),9),1))*(-1)` | `delta(close, 7) * (1 - rank(wma(volume / ts_mean(volume, 20), 9))) * -` |
| `HM:国泰君安191 Alpha#041` | rank_window | `-1*Rank(Max(Delta($vwap,3),5),1)` | `-1 * rank(max(delta(vwap, 3), 5))` |
| `HM:国泰君安191 Alpha#042` | rank_window | `-1*Rank(Std($high,10),1)*Corr($high,$volume,10)` | `-1 * rank(ts_std(high, 10)) * correlation(high, volume, 10)` |
| `HM:国泰君安191 Alpha#044` | rank_window | `Rank(WMA(Corr($low,Mean($volume,10),8),6),4)` | `ts_rank(wma(correlation(low, ts_mean(volume, 10), 8), 6), 4)` |
| `HM:国泰君安191 Alpha#045` | rank_window | `-1*Rank(Delta(Mean($close,5),2),1)*Rank(Corr($close,$open,5),1)` | `-1 * rank(delta(ts_mean(close, 5), 2)) * rank(correlation(close, open,` |
| `HM:国泰君安191 Alpha#048` | rank_window | `-1*Rank(Sign($close-Ref($close,1))+Sign(Ref($close,1)-Ref($close,2))+S` | `-1 * rank(sign(close - delay(close, 1)) + sign(delay(close, 1) - delay` |
| `HM:国泰君安191 Alpha#054` | rank_window | `-1*Rank(Std(Abs($close-$open),1)+($close-$open)+Corr($close,$open,10),` | `-1 * rank(ts_std(abs(close - open), 1) + (close - open) + correlation(` |
| `HM:国泰君安191 Alpha#056` | rank_window | `-1*Rank(Sum($close/Ref($close,1)-1,10)/Sum(Sum($close/Ref($close,1)-1,` | `-1 * rank(ts_sum(close / delay(close, 1) - 1, 10) / ts_sum(ts_sum(clos` |
| `HM:国泰君安191 Alpha#061` | rank_window | `-1*Rank(Max($vwap-$close,12), 1)` | `-1 * rank(max(vwap - close, 12))` |
| `HM:国泰君安191 Alpha#073` | rank_window | `-1*Rank(WMA(Corr($close,$volume,10),16),4)` | `-1 * ts_rank(wma(correlation(close, volume, 10), 16), 4)` |
| `HM:国泰君安191 Alpha#074` | rank_window | `Rank(Corr(Sum($low*0.35+$vwap*0.65,20),Sum(Mean($volume,60),20),7),1)` | `rank(correlation(ts_sum(low * 0.35 + vwap * 0.65, 20), ts_sum(ts_mean(` |
| `HM:国泰君安191 Alpha#077` | rank_window | `Less(Rank(WMA(($high+$low)/2+$high-($vwap+$high),20),1),Rank(WMA(Corr(` | `less(rank(wma((high + low) / 2 + high - (vwap + high), 20)), rank(wma(` |
| `HM:国泰君安191 Alpha#083` | rank_window | `-1*Rank(Cov(Rank($high,1),Rank($volume,1),5),1)` | `-1 * rank(cov(rank(high), rank(volume), 5))` |
| `HM:国泰君安191 Alpha#085` | rank_window | `Rank($volume/Mean($volume,20),20)*Rank(-1*Delta($close,7),8)` | `ts_rank(volume / ts_mean(volume, 20), 20) * ts_rank(-1 * delta(close, ` |
| `HM:国泰君安191 Alpha#087` | rank_window | `-1*Rank(WMA(Delta($vwap,4),7),1)` | `-1 * rank(wma(delta(vwap, 4), 7))` |
| `HM:国泰君安191 Alpha#091` | rank_window | `-1*Rank(WMA(Delta($close,2),8),1)` | `-1 * rank(wma(delta(close, 2), 8))` |
| `HM:国泰君安191 Alpha#092` | rank_window | `-1*Rank(WMA(Corr($high,$volume,5),5),1)` | `-1 * rank(wma(correlation(high, volume, 5), 5))` |
| `HM:国泰君安191 Alpha#093` | rank_window | `-1*Rank(WMA(Corr(Rank($vwap,1),Rank($volume,1),5),14),4)` | `-1 * ts_rank(wma(correlation(rank(vwap), rank(volume), 5), 14), 4)` |
| `HM:国泰君安191 Alpha#094` | rank_window | `-1*Rank(WMA(Corr($close,Mean($volume,60),9),14),1)` | `-1 * rank(wma(correlation(close, ts_mean(volume, 60), 9), 14))` |
| `HM:国泰君安191 Alpha#095` | rank_window | `-1*Rank(WMA(Corr(Rank($high,1),Rank(Mean($volume,15),1),9),8),1)` | `-1 * rank(wma(correlation(rank(high), rank(ts_mean(volume, 15)), 9), 8` |
| `HM:国泰君安191 Alpha#096` | rank_window | `-1*Max(Rank(Corr(Rank($vwap,1),Rank($volume,1),5),1),5)` | `-1 * max(rank(correlation(rank(vwap), rank(volume), 5)), 5)` |
| `HM:国泰君安191 Alpha#099` | rank_window | `-1*Rank(Cov(Rank($close,1),Rank($volume,1),5),1)` | `-1 * rank(cov(rank(close), rank(volume), 5))` |
| `HM:国泰君安191 Alpha#104` | rank_window | `-1*Delta(Corr($high,$volume,5),5)*Rank(Std($close,20),1)` | `-1 * delta(correlation(high, volume, 5), 5) * rank(ts_std(close, 20))` |
| `HM:国泰君安191 Alpha#105` | rank_window | `-1*Corr(Rank($open,1),Rank($volume,1),10)` | `-1 * correlation(rank(open), rank(volume), 10)` |
| `HM:国泰君安191 Alpha#107` | rank_window | `(-1*Rank(Delta($open,1),1))*Rank($open-Ref($close,1),1)*Rank(Delta($vo` | `-1 * rank(delta(open, 1)) * rank(open - delay(close, 1)) * rank(delta(` |
| `HM:国泰君安191 Alpha#108` | rank_window | `Sign(Rank($high-Min($high,2),1))*Power(Abs(Rank($high-Min($high,2),1))` | `sign(rank(high - min(high, 2))) * power(abs(rank(high - min(high, 2)))` |
| `HM:国泰君安191 Alpha#113` | rank_window | `-1*Rank(Sum(Ref($close,5),20)/20,1)*Corr($close,$volume,2)*Rank(Corr(S` | `-1 * rank(ts_sum(delay(close, 5), 20) / 20) * correlation(close, volum` |
| `HM:国泰君安191 Alpha#114` | rank_window | `Rank(Ref(Power(If($close/Ref($close,1)-1<0, Std($close/Ref($close,1)-1` | `rank(delay(power(If(close / delay(close, 1) - 1 < 0, ts_std(close / de` |
| `HM:国泰君安191 Alpha#115` | rank_window | `-1*Rank(Corr($high,$volume,30),1)*Rank($high,1)` | `-1 * rank(correlation(high, volume, 30)) * rank(high)` |
| `HM:国泰君安191 Alpha#117` | rank_window | `Rank($volume,32)*(1-Rank($close+$high-$low,16))*(1-Rank($close/Ref($cl` | `ts_rank(volume, 32) * (1 - ts_rank(close + high - low, 16)) * (1 - ts_` |
| `HM:国泰君安191 Alpha#119` | rank_window | `Rank(WMA(Corr($vwap,Sum(Mean($volume,5),26),5),7),1)-Rank(WMA(Rank(TsA` | `rank(wma(correlation(vwap, ts_sum(ts_mean(volume, 5), 26), 5), 7)) - r` |
| `HM:国泰君安191 Alpha#120` | rank_window | `Rank($vwap-$close,1)/Rank($vwap+$close,1)` | `rank(vwap - close) / rank(vwap + close)` |
| `HM:国泰君安191 Alpha#121` | rank_window | `Sign(Rank($vwap-Min($vwap,12),1))*Power(Abs(Rank($vwap-Min($vwap,12),1` | `sign(rank(vwap - min(vwap, 12))) * power(abs(rank(vwap - min(vwap, 12)` |
| `HM:国泰君安191 Alpha#123` | rank_window | `Rank(Corr(Sum(($high+$low)/2,20),Sum(Mean($volume,60),20),9),1)*Rank(C` | `rank(correlation(ts_sum((high + low) / 2, 20), ts_sum(ts_mean(volume, ` |
| `HM:国泰君安191 Alpha#124` | rank_window | `($close-$vwap)/WMA(Rank(TsArgmax($close,30),1),2)` | `(close - vwap) / wma(rank(tsargmax(close, 30)), 2)` |
| `HM:国泰君安191 Alpha#125` | rank_window | `Rank(WMA(Corr($vwap,Mean($volume,17),5),6),1)*Rank(WMA(Rank(Corr(Rank(` | `rank(wma(correlation(vwap, ts_mean(volume, 17), 5), 6)) * rank(wma(ts_` |
| `HM:国泰君安191 Alpha#130` | rank_window | `Rank(WMA(Corr(($high+$low)/2,Mean($volume,40),9),10),1)/Rank(WMA(Corr(` | `rank(wma(correlation((high + low) / 2, ts_mean(volume, 40), 9), 10)) /` |
| `HM:国泰君安191 Alpha#131` | rank_window | `Sign(Rank(Delta($vwap,1),1))*Power(Abs(Rank(Delta($vwap,1),1)), Abs(Ra` | `sign(rank(delta(vwap, 1))) * power(abs(rank(delta(vwap, 1))), abs(ts_r` |
| `HM:国泰君安191 Alpha#136` | rank_window | `-1*Rank(Delta($close/Ref($close,1),3),1)*Corr($open,$volume,10)` | `-1 * rank(delta(close / delay(close, 1), 3)) * correlation(open, volum` |
| `HM:国泰君安191 Alpha#137` | rank_window | `-1*Rank(WMA(Delta($close,2),8),1)*Rank(WMA(Corr($vwap,Mean($volume,20)` | `-1 * rank(wma(delta(close, 2), 8)) * rank(wma(correlation(vwap, ts_mea` |
| `HM:国泰君安191 Alpha#138` | rank_window | `-1*Rank(WMA(Std($low,10),6),1)*Rank(WMA(Corr($low,Mean($volume,10),10)` | `-1 * rank(wma(ts_std(low, 10), 6)) * rank(wma(correlation(low, ts_mean` |
| `HM:国泰君安191 Alpha#139` | rank_window | `-1*Rank(Delta($close,3),1)*Corr($open,$volume,10)` | `-1 * rank(delta(close, 3)) * correlation(open, volume, 10)` |
| `HM:国泰君安191 Alpha#140` | rank_window | `Less(Rank(WMA(Rank($open,1)+Rank($low,1)-Rank($high,1)-Rank($close,1),` | `less(rank(wma(rank(open) + rank(low) - rank(high) - rank(close), 8)), ` |
| `HM:国泰君安191 Alpha#141` | rank_window | `-1*Rank(Corr(Rank($high,1),Rank(Mean($volume,15),1),9),1)` | `-1 * rank(correlation(rank(high), rank(ts_mean(volume, 15)), 9))` |
| `HM:国泰君安191 Alpha#142` | rank_window | `-1*Rank(Rank($close,10),1)*Rank(Delta(Delta($close,1),1),1)*Rank(Rank(` | `-1 * rank(ts_rank(close, 10)) * rank(delta(delta(close, 1), 1)) * rank` |
| `HM:国泰君安191 Alpha#148` | rank_window | `Rank(Corr($open,Sum(Mean($volume,60),9),9),1)*Rank($open-$close+$open-` | `rank(correlation(open, ts_sum(ts_mean(volume, 60), 9), 9)) * rank(open` |
| `HM:国泰君安191 Alpha#156` | rank_window | `-1*Greater(Rank(WMA(Delta($vwap,5),3),1),Rank(WMA(Delta($open*0.85+$hi` | `-1 * greater(rank(wma(delta(vwap, 5), 3)), rank(wma(delta(open * 0.85 ` |
| `HM:国泰君安191 Alpha#159` | rank_window | `-1*Rank($close,1)*Rank(Delta($close,1),1)` | `-1 * rank(close) * rank(delta(close, 1))` |
| `HM:国泰君安191 Alpha#160` | rank_window | `Less(Rank(Rank(WMA(-1*Rank(Delta($close,2),1),8),1),1),5)+Rank(Delta($` | `less(rank(rank(wma(-1 * rank(delta(close, 2)), 8))), 5) + ts_rank(delt` |
| `HM:国泰君安191 Alpha#163` | rank_window | `Rank(Power(If($close>Ref($close,1), Std($close,20), 0), 2), 1)` | `rank(power(If(close > delay(close, 1), ts_std(close, 20), 0), 2))` |
| `HM:国泰君安191 Alpha#170` | rank_window | `Rank(($close/Ref($close,1)-1)*$volume,1)*Rank($vwap-Max($vwap,12),16)` | `rank((close / delay(close, 1) - 1) * volume) * ts_rank(vwap - max(vwap` |
| `HM:国泰君安191 Alpha#171` | rank_window | `-1*Rank($low,1)*Rank($open,1)*Rank($high,1)*Rank($close,1)` | `-1 * rank(low) * rank(open) * rank(high) * rank(close)` |
| `HM:国泰君安191 Alpha#176` | rank_window | `Corr(Rank(($close-Min($low,12))/(Max($high,12)-Min($low,12)+1e-12),1),` | `correlation(rank((close - min(low, 12)) / (max(high, 12) - min(low, 12` |
| `HM:国泰君安191 Alpha#179` | rank_window | `Rank(Corr($vwap,$volume,4),1)*Rank(Corr(Rank($low,1),Rank(Mean($volume` | `rank(correlation(vwap, volume, 4)) * rank(correlation(rank(low), rank(` |
| `HM:国泰君安191 Alpha#184` | rank_window | `Rank(Corr(Ref($open-$close,1),$close,200),1)+Rank($open-$close,1)` | `rank(correlation(delay(open - close, 1), close, 200)) + rank(open - cl` |
| `HM:国泰君安191 Alpha#185` | rank_window | `-1*Rank(Abs($close-Ref($close,1)),1)*Corr($close,$volume,10)` | `-1 * rank(abs(close - delay(close, 1))) * correlation(close, volume, 1` |
| `HM:国泰君安191 Alpha#191` | rank_window | `Rank(Corr(Mean($volume,20),$low,5)+(($high+$low)/2)-$close, 1)` | `rank(correlation(ts_mean(volume, 20), low, 5) + (high + low) / 2 - clo` |
| `HM:近1月收益横截面排名` | rank_window | `PriceRank($close, 20)` | `ts_rank(close, 20)` |
| `HM:52周价格区间位置` | rank_window | `PriceRank($close, 250)` | `ts_rank(close, 250)` |
| `HM:5日收盘时序百分位` | rank_window | `Rank($close, 5)` | `ts_rank(close, 5)` |
| `HM:10日收盘时序百分位` | rank_window | `Rank($close, 10)` | `ts_rank(close, 10)` |
| `HM:20日收盘时序百分位` | rank_window | `Rank($close, 20)` | `ts_rank(close, 20)` |
| `HM:30日收盘时序百分位` | rank_window | `Rank($close, 30)` | `ts_rank(close, 30)` |
| `HM:60日收盘时序百分位` | rank_window | `Rank($close, 60)` | `ts_rank(close, 60)` |
| `HM:成长因子（GROWTH）` | chinese | `net_profit_yoy (composite of growth metrics)` | `np_yoy` |
| `HM:换手率` | percent, chinese | `换手率 = 成交量 / 流通股本 × 100%` | `volume / float_shares * (100/100)` |
| `HM:5日平均换手率` | chinese | `过去5个交易日换手率的算术平均值` | `ts_mean(turn, 5)` |
| `HM:20日平均换手率（JQ/GM 风格因子体系）` | chinese | `过去20个交易日换手率的算术平均值` | `ts_mean(turn, 20)` |
| `HM:60日平均换手率` | chinese | `过去60个交易日换手率的算术平均值` | `ts_mean(turn, 60)` |
| `HM:120日平均换手率` | chinese | `过去120个交易日换手率的算术平均值` | `ts_mean(turn, 120)` |
| `HM:5日与120日平均换手率之比` | chinese | `5日平均换手率 / 120日平均换手率，反映短期交易活跃度变化` | `ts_mean(turn, 5) / ts_mean(turn, 120)` |
| `HM:20日与120日平均换手率之比` | chinese | `20日平均换手率 / 120日平均换手率` | `ts_mean(turn, 20) / ts_mean(turn, 120)` |
| `HM:40日平均换手率` | chinese | `过去40个市场交易日换手率的算术平均值，含当日，足40个有效值；百分数口径` | `ts_mean(turn, 40)` |
