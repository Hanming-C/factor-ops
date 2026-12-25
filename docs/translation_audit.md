# 翻译审计：错译风险清单（自动生成）

字典 `/Users/hanmingcui/Desktop/quant_research/site/factor-db/data/dictionary.csv`，共 1141 条；审计对象是**编译通过**的 1043 条。

两件事分开看：

- **疑似错译**：翻译前后「算子账」或「数字账」对不上 —— 结构被改了，必须人工确认；
- **需复核**：翻译时做过明确假设（百分号、三元、模糊窗口、期间单位等），逐条看假设是否成立。

| 结论 | 条数 |
|---|---:|
| 需复核 | 665 |
| 无改动 | 87 |
| 疑似错译 | 291 |

| 规则 | 命中条数 | 说明 |
|---|---:|---|
| platform_field | 877 | 平台字段/写法：$ 前缀、大写字段名、IndClass、ADVn |
| ledger_mismatch | 291 | 算子账/数字账对不上 |
| indicator | 94 | 技术指标名：按指标表展开成基础算子组合 |
| rank_window | 29 | Rank 带第二个参数：1 → 截面排名，≥2 → 时序排名 |
| period_unit | 17 | 期间单位：M→21 天 / Y→252 天 / D→1 天 |
| fuzzy_window | 15 | 模糊小数窗口：WorldQuant 公开公式的扰动量，已四舍五入取整 |
| chinese | 12 | 中文写法：字段名、N 日平均换手率、尾部说明从句 |
| ternary | 11 | 三元写法：a?b:c 改写成 if_else(a,b,c) |
| power | 11 | 幂号：a^b 改写成 pow(a,b) |
| assignment | 7 | 赋值写法：剥掉了「因子名 = 」前缀 |
| logical | 2 | 逻辑写法：|| / && 改写成 max / min（假定操作数是 1/0） |
| percent | 1 | 百分号：按 n/100 折算成小数口径（原式的 % 是作者的单位写法） |

## 疑似错译（291 条）

| 因子 | 规则 | 原文 | 翻译后 |
|---|---|---|---|
| `HM:WorldQuant Alpha#59` | platform_field, ledger_mismatch | `(-1 * Ts_Rank(decay_linear(correlation(IndNeutralize(((vwap * 0.728317` | `-1 * ts_rank(decay_linear(correlation(neutralize(vwap * 0.728317 + vwa` |
| `HM:WorldQuant Alpha#69` | power, platform_field, ledger_mismatch | `((rank(ts_max(delta(IndNeutralize(vwap, IndClass.industry), 2.72412), ` | `pow(rank(ts_max(delta(neutralize(vwap, industry), 3), 5)), ts_rank(cor` |
| `HM:WorldQuant Alpha#81` | fuzzy_window, power, ledger_mismatch | `((rank(Log(product(rank((rank(correlation(vwap, sum(adv10, 49.6054), 8` | `(rank(log(product(rank(pow(rank(correlation(vwap, ts_sum(ts_mean(amoun` |
| `HM:WorldQuant Alpha#88` | ledger_mismatch | `min(rank(decay_linear(((rank(open) + rank(low)) - (rank(high) + rank(c` | `min(rank(decay_linear(rank(open) + rank(low) - (rank(high) + rank(clos` |
| `HM:WorldQuant Alpha#74` | fuzzy_window, ledger_mismatch | `((rank(correlation(close, sum(adv30, 37.4843), 15.1365)) < rank(correl` | `(rank(correlation(close, ts_sum(ts_mean(amount, 30), 37), 15)) < rank(` |
| `HM:WorldQuant Alpha#62` | fuzzy_window, ledger_mismatch | `((rank(correlation(vwap, sum(adv20, 22.4101), 9.91009)) < rank(((rank(` | `(rank(correlation(vwap, ts_sum(ts_mean(amount, 20), 22), 10)) < rank(r` |
| `HM:WorldQuant Alpha#80` | power, platform_field, ledger_mismatch | `((rank(Sign(delta(IndNeutralize(((open * 0.868128) + (high * (1 - 0.86` | `pow(rank(sign(delta(neutralize(open * 0.868128 + high * (1 - 0.868128)` |
| `HM:WorldQuant Alpha#7` | ternary, ledger_mismatch | `((adv20 < volume) ? ((-1 * ts_rank(abs(delta(close, 7)), 60)) * sign(d` | `(if_else((ts_mean(amount, 20) < volume),((-1 * ts_rank(abs(delta(close` |
| `HM:WorldQuant Alpha#17` | ledger_mismatch | `(((-1 * rank(ts_rank(close, 10))) * rank(delta(delta(close, 1), 1))) *` | `(((-1 * rank(ts_rank(close, 10))) * rank(delta(delta(close, 1), 1))) *` |
| `HM:WorldQuant Alpha#21` | assignment, ternary, logical, ledger_mismatch | `((((sum(close, 8) / 8) + stddev(close, 8)) < (sum(close, 2) / 2)) ? (-` | `(if_else((((ts_sum(close, 8) / 8) + stddev(close, 8)) < (ts_sum(close,` |
| `HM:WorldQuant Alpha#25` | ledger_mismatch | `rank(((((-1 * returns) * adv20) * vwap) * (high - close)))` | `rank(((((-1 * returns) * ts_mean(amount, 20)) * vwap) * (high - close)` |
| `HM:WorldQuant Alpha#28` | ledger_mismatch | `scale(((correlation(adv20, low, 5) + ((high + low) / 2)) - close))` | `scale(((correlation(ts_mean(amount, 20), low, 5) + ((high + low) / 2))` |
| `HM:WorldQuant Alpha#31` | ledger_mismatch | `((rank(rank(rank(decay_linear((-1 * rank(rank(delta(close, 10)))), 10)` | `((rank(rank(rank(decay_linear((-1 * rank(rank(delta(close, 10)))), 10)` |
| `HM:WorldQuant Alpha#36` | ledger_mismatch | `(((((2.21 * rank(correlation((close - open), delay(volume, 1), 15))) +` | `(((((2.21 * rank(correlation((close - open), delay(volume, 1), 15))) +` |
| `HM:WorldQuant Alpha#39` | ledger_mismatch | `((-1 * rank((delta(close, 7) * (1 - rank(decay_linear((volume / adv20)` | `((-1 * rank((delta(close, 7) * (1 - rank(decay_linear((volume / ts_mea` |
| `HM:WorldQuant Alpha#43` | ledger_mismatch | `(ts_rank((volume / adv20), 20) * ts_rank((-1 * delta(close, 7)), 8))` | `(ts_rank((volume / ts_mean(amount, 20)), 20) * ts_rank((-1 * delta(clo` |
| `HM:WorldQuant Alpha#47` | ledger_mismatch | `((((rank((1 / close)) * volume) / adv20) * ((high * rank((high - close` | `((((rank((1 / close)) * volume) / ts_mean(amount, 20)) * ((high * rank` |
| `HM:WorldQuant Alpha#61` | fuzzy_window, ledger_mismatch | `(rank((vwap - ts_min(vwap, 16.1219))) < rank(correlation(vwap, adv180,` | `rank(vwap - ts_min(vwap, 16)) < rank(correlation(vwap, ts_mean(amount,` |
| `HM:WorldQuant Alpha#64` | fuzzy_window, ledger_mismatch | `((rank(correlation(sum(((open * 0.178404) + (low * (1 - 0.178404))), 1` | `(rank(correlation(ts_sum(open * 0.178404 + low * (1 - 0.178404), 13), ` |
| `HM:WorldQuant Alpha#65` | fuzzy_window, ledger_mismatch | `((rank(correlation(((open * 0.00817205) + (vwap * (1 - 0.00817205))), ` | `(rank(correlation(open * 0.00817205 + vwap * (1 - 0.00817205), ts_sum(` |
| `HM:WorldQuant Alpha#68` | ledger_mismatch | `((Ts_Rank(correlation(rank(high), rank(adv15), 8.91644), 13.9333) < ra` | `(ts_rank(correlation(rank(high), rank(ts_mean(amount, 15)), 9), 14) < ` |
| `HM:WorldQuant Alpha#72` | ledger_mismatch | `(rank(decay_linear(correlation(((high + low) / 2), adv40, 8.93345), 10` | `rank(decay_linear(correlation((high + low) / 2, ts_mean(amount, 40), 9` |
| `HM:WorldQuant Alpha#75` | ledger_mismatch | `(rank(correlation(vwap, volume, 4.24304)) < rank(correlation(rank(low)` | `rank(correlation(vwap, volume, 4)) < rank(correlation(rank(low), rank(` |
| `HM:WorldQuant Alpha#77` | ledger_mismatch | `min(rank(decay_linear(((((high + low) / 2) + high) - (vwap + high)), 2` | `min(rank(decay_linear((high + low) / 2 + high - (vwap + high), 20)), r` |
| `HM:WorldQuant Alpha#78` | fuzzy_window, power, ledger_mismatch | `(rank(correlation(sum(((low * 0.352233) + (vwap * (1 - 0.352233))), 19` | `pow(rank(correlation(ts_sum(low * 0.352233 + vwap * (1 - 0.352233), 20` |
| `HM:WorldQuant Alpha#85` | power, ledger_mismatch | `(rank(correlation(((high * 0.876703) + (close * (1 - 0.876703))), adv3` | `pow(rank(correlation(high * 0.876703 + close * (1 - 0.876703), ts_mean` |
| `HM:WorldQuant Alpha#87` | platform_field, ledger_mismatch | `(max(rank(decay_linear(delta(((close * 0.369701) + (vwap * (1 - 0.3697` | `max(rank(decay_linear(delta(close * 0.369701 + vwap * (1 - 0.369701), ` |
| `HM:WorldQuant Alpha#89` | platform_field, ledger_mismatch | `(Ts_Rank(decay_linear(correlation(((low * 0.967285) + (low * (1 - 0.96` | `ts_rank(decay_linear(correlation(low * 0.967285 + low * (1 - 0.967285)` |
| `HM:WorldQuant Alpha#91` | platform_field, ledger_mismatch | `((Ts_Rank(decay_linear(decay_linear(correlation(IndNeutralize(close, I` | `(ts_rank(decay_linear(decay_linear(correlation(neutralize(close, indus` |
| `HM:WorldQuant Alpha#92` | ledger_mismatch | `min(Ts_Rank(decay_linear(((((high + low) / 2) + close) < (low + open))` | `min(ts_rank(decay_linear((high + low) / 2 + close < low + open, 15), 1` |
| `HM:WorldQuant Alpha#93` | platform_field, ledger_mismatch | `(Ts_Rank(decay_linear(correlation(IndNeutralize(vwap, IndClass.industr` | `ts_rank(decay_linear(correlation(neutralize(vwap, industry), ts_mean(a` |
| `HM:WorldQuant Alpha#94` | fuzzy_window, power, ledger_mismatch | `((rank((vwap - ts_min(vwap, 11.5783)))^Ts_Rank(correlation(Ts_Rank(vwa` | `pow(rank(vwap - ts_min(vwap, 12)), ts_rank(correlation(ts_rank(vwap, 2` |
| `HM:WorldQuant Alpha#95` | fuzzy_window, power, ledger_mismatch | `(rank((open - ts_min(open, 12.4105))) < Ts_Rank((rank(correlation(sum(` | `rank(open - ts_min(open, 12)) < ts_rank(pow(rank(correlation(ts_sum((h` |
| `HM:WorldQuant Alpha#98` | fuzzy_window, ledger_mismatch | `(rank(decay_linear(correlation(vwap, sum(adv5, 26.4719), 4.58418), 7.1` | `rank(decay_linear(correlation(vwap, ts_sum(ts_mean(amount, 5), 26), 5)` |
| `HM:WorldQuant Alpha#99` | fuzzy_window, ledger_mismatch | `((rank(correlation(sum(((high + low) / 2), 19.8975), sum(adv60, 19.897` | `(rank(correlation(ts_sum((high + low) / 2, 20), ts_sum(ts_mean(amount,` |
| `HM:国泰君安191 Alpha#001` | platform_field, ledger_mismatch | `Rank(-1*Corr(Rank(Delta(Log($volume+1),1),6), Rank(($close-$open)/$ope` | `rank(-1 * correlation(ts_rank(delta(log(volume + 1), 1), 6), ts_rank((` |
| `HM:国泰君安191 Alpha#004` | platform_field, ledger_mismatch | `If(Mean($close,8)+Std($close,8)<Mean($close,2), -1, If(Mean($close,2)<` | `If(ts_mean(close,8)+ts_std(close,8)<ts_mean(close,2), -1, If(ts_mean(c` |
| `HM:国泰君安191 Alpha#006` | platform_field, ledger_mismatch | `-1*Rank(Sign(Delta($open*0.85+$high*0.15, 4)), 1)` | `-1 * rank(sign(delta(open * 0.85 + high * 0.15, 4)))` |
| `HM:国泰君安191 Alpha#007` | platform_field, ledger_mismatch | `(Rank(Max($vwap-$close,3),1)+Rank(Min($vwap-$close,3),1))*Rank(Delta($` | `(rank(max(vwap - close, 3)) + rank(min(vwap - close, 3))) * rank(delta` |
| `HM:国泰君安191 Alpha#008` | platform_field, ledger_mismatch | `-1*Rank(Delta((($high+$low)/2)*0.2+$vwap*0.8, 4), 1)` | `-1 * rank(delta((high + low) / 2 * 0.2 + vwap * 0.8, 4))` |
| `HM:国泰君安191 Alpha#010` | platform_field, ledger_mismatch | `Rank(Max(Power(If($close/Ref($close,1)-1<0, Std($close/Ref($close,1)-1` | `rank(max(power(If(close / delay(close, 1) - 1 < 0, ts_std(close / dela` |
| `HM:国泰君安191 Alpha#012` | platform_field, ledger_mismatch | `Rank($open-Sum($vwap,10)/10,1)*(-1*Rank(Abs($close-$vwap),1))` | `rank(open - ts_sum(vwap, 10) / 10) * (-1 * rank(abs(close - vwap)))` |
| `HM:国泰君安191 Alpha#016` | rank_window, platform_field, ledger_mismatch | `-1*Max(Rank(Corr(Rank($volume,1), Rank($vwap,1), 5), 1), 5)` | `-1 * max(rank(correlation(rank(volume), rank(vwap), 5)), 5)` |
| `HM:国泰君安191 Alpha#017` | platform_field, ledger_mismatch | `Sign(Rank($vwap-Max($vwap,15),1))*Power(Abs(Rank($vwap-Max($vwap,15),1` | `sign(rank(vwap - max(vwap, 15))) * power(abs(rank(vwap - max(vwap, 15)` |
| `HM:国泰君安191 Alpha#021` | platform_field, ledger_mismatch | `Slope(Mean($close,6), 6)/$close` | `slope(ts_mean(close,6), 6)/close` |
| `HM:国泰君安191 Alpha#022` | platform_field, ledger_mismatch | `SMA(($close-Mean($close,6))/Mean($close,6)-Ref(($close-Mean($close,6))` | `sma((close-ts_mean(close,6))/ts_mean(close,6)-delay((close-ts_mean(clo` |
| `HM:国泰君安191 Alpha#025` | platform_field, ledger_mismatch | `(-1*Rank(Delta($close,7)*(1-Rank(WMA($volume/Mean($volume,20),9),1)),1` | `-1 * rank(delta(close, 7) * (1 - rank(wma(volume / ts_mean(volume, 20)` |
| `HM:国泰君安191 Alpha#026` | platform_field, ledger_mismatch | `(Mean($close,7)-$close)+Corr($vwap, Ref($close,5), 30)` | `(ts_mean(close,7)-close)+correlation(vwap, delay(close,5), 30)` |
| `HM:国泰君安191 Alpha#031` | platform_field, ledger_mismatch | `($close-Mean($close,12))/Mean($close,12)*100` | `(close-ts_mean(close,12))/ts_mean(close,12)*100` |
| `HM:国泰君安191 Alpha#032` | rank_window, platform_field, ledger_mismatch | `-1*Corr($high, Rank($volume,1), 5)` | `-1 * correlation(high, rank(volume), 5)` |
| `HM:国泰君安191 Alpha#034` | platform_field, ledger_mismatch | `Mean($close,12)/$close` | `ts_mean(close,12)/close` |
| `HM:国泰君安191 Alpha#036` | platform_field, ledger_mismatch | `Rank(Corr($close,$volume,15),1)*Rank(Delta($close,5),1)` | `rank(correlation(close, volume, 15)) * rank(delta(close, 5))` |
| `HM:国泰君安191 Alpha#037` | platform_field, ledger_mismatch | `-1*Rank(Delta($open,1),1)` | `-1 * rank(delta(open, 1))` |
| `HM:国泰君安191 Alpha#038` | platform_field, ledger_mismatch | `If(Mean($high,20)<$high, -1*Delta($high,2), 0)` | `If(ts_mean(high,20)<high, -1*delta(high,2), 0)` |
| `HM:国泰君安191 Alpha#039` | platform_field, ledger_mismatch | `Delta($close,7)*(1-Rank(WMA($volume/Mean($volume,20),9),1))*(-1)` | `delta(close, 7) * (1 - rank(wma(volume / ts_mean(volume, 20), 9))) * -` |
| `HM:国泰君安191 Alpha#041` | platform_field, ledger_mismatch | `-1*Rank(Max(Delta($vwap,3),5),1)` | `-1 * rank(max(delta(vwap, 3), 5))` |
| `HM:国泰君安191 Alpha#042` | platform_field, ledger_mismatch | `-1*Rank(Std($high,10),1)*Corr($high,$volume,10)` | `-1 * rank(ts_std(high, 10)) * correlation(high, volume, 10)` |
| `HM:国泰君安191 Alpha#044` | platform_field, ledger_mismatch | `Rank(WMA(Corr($low,Mean($volume,10),8),6),4)` | `ts_rank(wma(correlation(low, ts_mean(volume, 10), 8), 6), 4)` |
| `HM:国泰君安191 Alpha#045` | platform_field, ledger_mismatch | `-1*Rank(Delta(Mean($close,5),2),1)*Rank(Corr($close,$open,5),1)` | `-1 * rank(delta(ts_mean(close, 5), 2)) * rank(correlation(close, open,` |
| `HM:国泰君安191 Alpha#046` | platform_field, ledger_mismatch | `(Mean($close,3)+Mean($close,6)+Mean($close,12)+Mean($close,24))/(4*$cl` | `(ts_mean(close,3)+ts_mean(close,6)+ts_mean(close,12)+ts_mean(close,24)` |
| `HM:国泰君安191 Alpha#048` | platform_field, ledger_mismatch | `-1*Rank(Sign($close-Ref($close,1))+Sign(Ref($close,1)-Ref($close,2))+S` | `-1 * rank(sign(close - delay(close, 1)) + sign(delay(close, 1) - delay` |
| `HM:国泰君安191 Alpha#053` | platform_field, ledger_mismatch | `Mean($close>Ref($close,1), 12)*100` | `ts_mean(close>delay(close,1), 12)*100` |
| `HM:国泰君安191 Alpha#054` | platform_field, ledger_mismatch | `-1*Rank(Std(Abs($close-$open),1)+($close-$open)+Corr($close,$open,10),` | `-1 * rank(ts_std(abs(close - open), 1) + (close - open) + correlation(` |
| `HM:国泰君安191 Alpha#055` | platform_field, ledger_mismatch | `Sum(($close/Ref($close,1)-1)*$volume/Mean($volume,20), 20)` | `ts_sum((close/delay(close,1)-1)*volume/ts_mean(volume,20), 20)` |
| `HM:国泰君安191 Alpha#056` | platform_field, ledger_mismatch | `-1*Rank(Sum($close/Ref($close,1)-1,10)/Sum(Sum($close/Ref($close,1)-1,` | `-1 * rank(ts_sum(close / delay(close, 1) - 1, 10) / ts_sum(ts_sum(clos` |
| `HM:国泰君安191 Alpha#058` | platform_field, ledger_mismatch | `Mean($close>Ref($close,1), 20)*100` | `ts_mean(close>delay(close,1), 20)*100` |
| `HM:国泰君安191 Alpha#061` | platform_field, ledger_mismatch | `-1*Rank(Max($vwap-$close,12), 1)` | `-1 * rank(max(vwap - close, 12))` |
| `HM:国泰君安191 Alpha#065` | platform_field, ledger_mismatch | `Mean($close,6)/$close` | `ts_mean(close,6)/close` |
| `HM:国泰君安191 Alpha#066` | platform_field, ledger_mismatch | `($close-Mean($close,6))/Mean($close,6)*100` | `(close-ts_mean(close,6))/ts_mean(close,6)*100` |
| `HM:国泰君安191 Alpha#070` | ledger_mismatch | `Std(Amount(), 6)` | `ts_std(amount, 6)` |
| `HM:国泰君安191 Alpha#071` | platform_field, ledger_mismatch | `($close-Mean($close,24))/Mean($close,24)*100` | `(close-ts_mean(close,24))/ts_mean(close,24)*100` |
| `HM:国泰君安191 Alpha#073` | platform_field, ledger_mismatch | `-1*Rank(WMA(Corr($close,$volume,10),16),4)` | `-1 * ts_rank(wma(correlation(close, volume, 10), 16), 4)` |
| `HM:国泰君安191 Alpha#074` | platform_field, ledger_mismatch | `Rank(Corr(Sum($low*0.35+$vwap*0.65,20),Sum(Mean($volume,60),20),7),1)` | `rank(correlation(ts_sum(low * 0.35 + vwap * 0.65, 20), ts_sum(ts_mean(` |
| `HM:国泰君安191 Alpha#075` | platform_field, ledger_mismatch | `Mean($close>$open, 50)` | `ts_mean(close>open, 50)` |
| `HM:国泰君安191 Alpha#076` | platform_field, ledger_mismatch | `Std(Abs($close/Ref($close,1)-1)/($volume+1e-12),20)/(Mean(Abs($close/R` | `ts_std(abs(close/delay(close,1)-1)/(volume+1e-12),20)/(ts_mean(abs(clo` |
| `HM:国泰君安191 Alpha#077` | platform_field, ledger_mismatch | `Less(Rank(WMA(($high+$low)/2+$high-($vwap+$high),20),1),Rank(WMA(Corr(` | `less(rank(wma((high + low) / 2 + high - (vwap + high), 20)), rank(wma(` |
| `HM:国泰君安191 Alpha#083` | rank_window, platform_field, ledger_mismatch | `-1*Rank(Cov(Rank($high,1),Rank($volume,1),5),1)` | `-1 * rank(cov(rank(high), rank(volume), 5))` |
| `HM:国泰君安191 Alpha#085` | platform_field, ledger_mismatch | `Rank($volume/Mean($volume,20),20)*Rank(-1*Delta($close,7),8)` | `ts_rank(volume / ts_mean(volume, 20), 20) * ts_rank(-1 * delta(close, ` |
| `HM:国泰君安191 Alpha#087` | platform_field, ledger_mismatch | `-1*Rank(WMA(Delta($vwap,4),7),1)` | `-1 * rank(wma(delta(vwap, 4), 7))` |
| `HM:国泰君安191 Alpha#091` | platform_field, ledger_mismatch | `-1*Rank(WMA(Delta($close,2),8),1)` | `-1 * rank(wma(delta(close, 2), 8))` |
| `HM:国泰君安191 Alpha#092` | platform_field, ledger_mismatch | `-1*Rank(WMA(Corr($high,$volume,5),5),1)` | `-1 * rank(wma(correlation(high, volume, 5), 5))` |
| `HM:国泰君安191 Alpha#093` | rank_window, platform_field, ledger_mismatch | `-1*Rank(WMA(Corr(Rank($vwap,1),Rank($volume,1),5),14),4)` | `-1 * ts_rank(wma(correlation(rank(vwap), rank(volume), 5), 14), 4)` |
| `HM:国泰君安191 Alpha#094` | platform_field, ledger_mismatch | `-1*Rank(WMA(Corr($close,Mean($volume,60),9),14),1)` | `-1 * rank(wma(correlation(close, ts_mean(volume, 60), 9), 14))` |
| `HM:国泰君安191 Alpha#095` | rank_window, platform_field, ledger_mismatch | `-1*Rank(WMA(Corr(Rank($high,1),Rank(Mean($volume,15),1),9),8),1)` | `-1 * rank(wma(correlation(rank(high), rank(ts_mean(volume, 15)), 9), 8` |
| `HM:国泰君安191 Alpha#096` | rank_window, platform_field, ledger_mismatch | `-1*Max(Rank(Corr(Rank($vwap,1),Rank($volume,1),5),1),5)` | `-1 * max(rank(correlation(rank(vwap), rank(volume), 5)), 5)` |
| `HM:国泰君安191 Alpha#098` | platform_field, ledger_mismatch | `If(Delta(Mean($close,100),100)/Ref($close,100)<=0.05, -1*($close-Min($` | `If(delta(ts_mean(close,100),100)/delay(close,100)<=0.05, -1*(close-min` |
| `HM:国泰君安191 Alpha#099` | rank_window, platform_field, ledger_mismatch | `-1*Rank(Cov(Rank($close,1),Rank($volume,1),5),1)` | `-1 * rank(cov(rank(close), rank(volume), 5))` |
| `HM:国泰君安191 Alpha#104` | platform_field, ledger_mismatch | `-1*Delta(Corr($high,$volume,5),5)*Rank(Std($close,20),1)` | `-1 * delta(correlation(high, volume, 5), 5) * rank(ts_std(close, 20))` |
| `HM:国泰君安191 Alpha#105` | rank_window, platform_field, ledger_mismatch | `-1*Corr(Rank($open,1),Rank($volume,1),10)` | `-1 * correlation(rank(open), rank(volume), 10)` |
| `HM:国泰君安191 Alpha#107` | platform_field, ledger_mismatch | `(-1*Rank(Delta($open,1),1))*Rank($open-Ref($close,1),1)*Rank(Delta($vo` | `-1 * rank(delta(open, 1)) * rank(open - delay(close, 1)) * rank(delta(` |
| `HM:国泰君安191 Alpha#108` | platform_field, ledger_mismatch | `Sign(Rank($high-Min($high,2),1))*Power(Abs(Rank($high-Min($high,2),1))` | `sign(rank(high - min(high, 2))) * power(abs(rank(high - min(high, 2)))` |
| `HM:国泰君安191 Alpha#113` | platform_field, ledger_mismatch | `-1*Rank(Sum(Ref($close,5),20)/20,1)*Corr($close,$volume,2)*Rank(Corr(S` | `-1 * rank(ts_sum(delay(close, 5), 20) / 20) * correlation(close, volum` |
| `HM:国泰君安191 Alpha#114` | platform_field, ledger_mismatch | `Rank(Ref(Power(If($close/Ref($close,1)-1<0, Std($close/Ref($close,1)-1` | `rank(delay(power(If(close / delay(close, 1) - 1 < 0, ts_std(close / de` |
| `HM:国泰君安191 Alpha#115` | rank_window, platform_field, ledger_mismatch | `-1*Rank(Corr($high,$volume,30),1)*Rank($high,1)` | `-1 * rank(correlation(high, volume, 30)) * rank(high)` |
| `HM:国泰君安191 Alpha#119` | rank_window, platform_field, ledger_mismatch | `Rank(WMA(Corr($vwap,Sum(Mean($volume,5),26),5),7),1)-Rank(WMA(Rank(TsA` | `rank(wma(correlation(vwap, ts_sum(ts_mean(volume, 5), 26), 5), 7)) - r` |
| `HM:国泰君安191 Alpha#120` | rank_window, platform_field, ledger_mismatch | `Rank($vwap-$close,1)/Rank($vwap+$close,1)` | `rank(vwap - close) / rank(vwap + close)` |
| `HM:国泰君安191 Alpha#121` | rank_window, platform_field, ledger_mismatch | `Sign(Rank($vwap-Min($vwap,12),1))*Power(Abs(Rank($vwap-Min($vwap,12),1` | `sign(rank(vwap - min(vwap, 12))) * power(abs(rank(vwap - min(vwap, 12)` |
| `HM:国泰君安191 Alpha#123` | platform_field, ledger_mismatch | `Rank(Corr(Sum(($high+$low)/2,20),Sum(Mean($volume,60),20),9),1)*Rank(C` | `rank(correlation(ts_sum((high + low) / 2, 20), ts_sum(ts_mean(volume, ` |
| `HM:国泰君安191 Alpha#124` | platform_field, ledger_mismatch | `($close-$vwap)/WMA(Rank(TsArgmax($close,30),1),2)` | `(close - vwap) / wma(rank(tsargmax(close, 30)), 2)` |
| `HM:国泰君安191 Alpha#125` | rank_window, platform_field, ledger_mismatch | `Rank(WMA(Corr($vwap,Mean($volume,17),5),6),1)*Rank(WMA(Rank(Corr(Rank(` | `rank(wma(correlation(vwap, ts_mean(volume, 17), 5), 6)) * rank(wma(ts_` |
| `HM:国泰君安191 Alpha#130` | rank_window, platform_field, ledger_mismatch | `Rank(WMA(Corr(($high+$low)/2,Mean($volume,40),9),10),1)/Rank(WMA(Corr(` | `rank(wma(correlation((high + low) / 2, ts_mean(volume, 40), 9), 10)) /` |
| `HM:国泰君安191 Alpha#131` | platform_field, ledger_mismatch | `Sign(Rank(Delta($vwap,1),1))*Power(Abs(Rank(Delta($vwap,1),1)), Abs(Ra` | `sign(rank(delta(vwap, 1))) * power(abs(rank(delta(vwap, 1))), abs(ts_r` |
| `HM:国泰君安191 Alpha#132` | ledger_mismatch | `Mean(Amount(), 20)` | `ts_mean(amount, 20)` |
| `HM:国泰君安191 Alpha#136` | platform_field, ledger_mismatch | `-1*Rank(Delta($close/Ref($close,1),3),1)*Corr($open,$volume,10)` | `-1 * rank(delta(close / delay(close, 1), 3)) * correlation(open, volum` |
| `HM:国泰君安191 Alpha#137` | platform_field, ledger_mismatch | `-1*Rank(WMA(Delta($close,2),8),1)*Rank(WMA(Corr($vwap,Mean($volume,20)` | `-1 * rank(wma(delta(close, 2), 8)) * rank(wma(correlation(vwap, ts_mea` |
| `HM:国泰君安191 Alpha#138` | platform_field, ledger_mismatch | `-1*Rank(WMA(Std($low,10),6),1)*Rank(WMA(Corr($low,Mean($volume,10),10)` | `-1 * rank(wma(ts_std(low, 10), 6)) * rank(wma(correlation(low, ts_mean` |
| `HM:国泰君安191 Alpha#139` | platform_field, ledger_mismatch | `-1*Rank(Delta($close,3),1)*Corr($open,$volume,10)` | `-1 * rank(delta(close, 3)) * correlation(open, volume, 10)` |
| `HM:国泰君安191 Alpha#140` | rank_window, platform_field, ledger_mismatch | `Less(Rank(WMA(Rank($open,1)+Rank($low,1)-Rank($high,1)-Rank($close,1),` | `less(rank(wma(rank(open) + rank(low) - rank(high) - rank(close), 8)), ` |
| `HM:国泰君安191 Alpha#141` | rank_window, platform_field, ledger_mismatch | `-1*Rank(Corr(Rank($high,1),Rank(Mean($volume,15),1),9),1)` | `-1 * rank(correlation(rank(high), rank(ts_mean(volume, 15)), 9))` |
| `HM:国泰君安191 Alpha#142` | rank_window, platform_field, ledger_mismatch | `-1*Rank(Rank($close,10),1)*Rank(Delta(Delta($close,1),1),1)*Rank(Rank(` | `-1 * rank(ts_rank(close, 10)) * rank(delta(delta(close, 1), 1)) * rank` |
| `HM:国泰君安191 Alpha#143` | platform_field, ledger_mismatch | `If($close>Ref($close,1), ($close-Ref($close,1))/Ref($close,1), 1/Mean(` | `If(close>delay(close,1), (close-delay(close,1))/delay(close,1), 1/ts_m` |
| `HM:国泰君安191 Alpha#144` | platform_field, ledger_mismatch | `Sum(If($close<Ref($close,1), Abs($close/Ref($close,1)-1)/(Amount()+1e-` | `ts_sum(If(close<delay(close,1), abs(close/delay(close,1)-1)/(amount+1e` |
| `HM:国泰君安191 Alpha#145` | platform_field, ledger_mismatch | `(Mean($volume,9)-Mean($volume,26))/Mean($volume,12)*100` | `(ts_mean(volume,9)-ts_mean(volume,26))/ts_mean(volume,12)*100` |
| `HM:国泰君安191 Alpha#146` | platform_field, ledger_mismatch | `Mean(($close/Ref($close,1)-1-(Mean($close,20)-Ref(Mean($close,20),1))/` | `ts_mean((close/delay(close,1)-1-(ts_mean(close,20)-delay(ts_mean(close` |
| `HM:国泰君安191 Alpha#147` | platform_field, ledger_mismatch | `Slope(Mean($close,12), 12)/$close` | `slope(ts_mean(close,12), 12)/close` |
| `HM:国泰君安191 Alpha#148` | platform_field, ledger_mismatch | `Rank(Corr($open,Sum(Mean($volume,60),9),9),1)*Rank($open-$close+$open-` | `rank(correlation(open, ts_sum(ts_mean(volume, 60), 9), 9)) * rank(open` |
| `HM:国泰君安191 Alpha#149` | platform_field, ledger_mismatch | `Slope(Mean($volume,12), 12)/($volume+1e-12)` | `slope(ts_mean(volume,12), 12)/(volume+1e-12)` |
| `HM:国泰君安191 Alpha#152` | platform_field, ledger_mismatch | `SMA(Mean(Ref(SMA($high-$low,9,1),1),12)-Mean(Ref(SMA($high-$low,9,1),1` | `sma(ts_mean(delay(sma(high-low,9,1),1),12)-ts_mean(delay(sma(high-low,` |
| `HM:国泰君安191 Alpha#154` | platform_field, ledger_mismatch | `($vwap-Min($vwap,16))-Corr($vwap,Mean($volume,180),18)` | `(vwap-min(vwap,16))-correlation(vwap,ts_mean(volume,180),18)` |
| `HM:国泰君安191 Alpha#156` | platform_field, ledger_mismatch | `-1*Greater(Rank(WMA(Delta($vwap,5),3),1),Rank(WMA(Delta($open*0.85+$hi` | `-1 * greater(rank(wma(delta(vwap, 5), 3)), rank(wma(delta(open * 0.85 ` |
| `HM:国泰君安191 Alpha#159` | rank_window, platform_field, ledger_mismatch | `-1*Rank($close,1)*Rank(Delta($close,1),1)` | `-1 * rank(close) * rank(delta(close, 1))` |
| `HM:国泰君安191 Alpha#160` | platform_field, ledger_mismatch | `Less(Rank(Rank(WMA(-1*Rank(Delta($close,2),1),8),1),1),5)+Rank(Delta($` | `less(rank(rank(wma(-1 * rank(delta(close, 2)), 8))), 5) + ts_rank(delt` |
| `HM:国泰君安191 Alpha#161` | platform_field, ledger_mismatch | `Mean(Greater(Greater($high-$low,Abs(Ref($close,1)-$high)),Abs(Ref($clo` | `ts_mean(greater(greater(high-low,abs(delay(close,1)-high)),abs(delay(c` |
| `HM:国泰君安191 Alpha#163` | platform_field, ledger_mismatch | `Rank(Power(If($close>Ref($close,1), Std($close,20), 0), 2), 1)` | `rank(power(If(close > delay(close, 1), ts_std(close, 20), 0), 2))` |
| `HM:国泰君安191 Alpha#165` | platform_field, ledger_mismatch | `Max($close/Mean($volume,20), 60)/(Min($close/Mean($volume,20), 60)+1e-` | `max(close/ts_mean(volume,20), 60)/(min(close/ts_mean(volume,20), 60)+1` |
| `HM:国泰君安191 Alpha#166` | platform_field, ledger_mismatch | `-20*Power(19,1.5)*Sum($close/Ref($close,1)-1-Mean($close/Ref($close,1)` | `-20*power(19,1.5)*ts_sum(close/delay(close,1)-1-ts_mean(close/delay(cl` |
| `HM:国泰君安191 Alpha#168` | platform_field, ledger_mismatch | `-1*$volume/Mean($volume,20)` | `-1*volume/ts_mean(volume,20)` |
| `HM:国泰君安191 Alpha#169` | platform_field, ledger_mismatch | `SMA(Mean(Ref(SMA($close-Ref($close,1),9,1),1),12)-Mean(Ref(SMA($close-` | `sma(ts_mean(delay(sma(close-delay(close,1),9,1),1),12)-ts_mean(delay(s` |
| `HM:国泰君安191 Alpha#170` | platform_field, ledger_mismatch | `Rank(($close/Ref($close,1)-1)*$volume,1)*Rank($vwap-Max($vwap,12),16)` | `rank((close / delay(close, 1) - 1) * volume) * ts_rank(vwap - max(vwap` |
| `HM:国泰君安191 Alpha#171` | rank_window, platform_field, ledger_mismatch | `-1*Rank($low,1)*Rank($open,1)*Rank($high,1)*Rank($close,1)` | `-1 * rank(low) * rank(open) * rank(high) * rank(close)` |
| `HM:国泰君安191 Alpha#172` | platform_field, ledger_mismatch | `Mean(Abs(Sum(Log($close/Ref($close,1)),6)/6-Log($close/Ref($close,20))` | `ts_mean(abs(ts_sum(log(close/delay(close,1)),6)/6-log(close/delay(clos` |
| `HM:国泰君安191 Alpha#175` | platform_field, ledger_mismatch | `Mean(Greater(Greater($high-$low,Abs(Ref($close,1)-$high)),Abs(Ref($clo` | `ts_mean(greater(greater(high-low,abs(delay(close,1)-high)),abs(delay(c` |
| `HM:国泰君安191 Alpha#176` | rank_window, platform_field, ledger_mismatch | `Corr(Rank(($close-Min($low,12))/(Max($high,12)-Min($low,12)+1e-12),1),` | `correlation(rank((close - min(low, 12)) / (max(high, 12) - min(low, 12` |
| `HM:国泰君安191 Alpha#179` | rank_window, platform_field, ledger_mismatch | `Rank(Corr($vwap,$volume,4),1)*Rank(Corr(Rank($low,1),Rank(Mean($volume` | `rank(correlation(vwap, volume, 4)) * rank(correlation(rank(low), rank(` |
| `HM:国泰君安191 Alpha#180` | platform_field, ledger_mismatch | `Mean($volume,7)/Mean($volume,20)` | `ts_mean(volume,7)/ts_mean(volume,20)` |
| `HM:国泰君安191 Alpha#181` | platform_field, ledger_mismatch | `Sum(If($close>Ref($close,1), $volume, 0), 20)/Mean($volume,20)` | `ts_sum(If(close>delay(close,1), volume, 0), 20)/ts_mean(volume,20)` |
| `HM:国泰君安191 Alpha#184` | rank_window, platform_field, ledger_mismatch | `Rank(Corr(Ref($open-$close,1),$close,200),1)+Rank($open-$close,1)` | `rank(correlation(delay(open - close, 1), close, 200)) + rank(open - cl` |
| `HM:国泰君安191 Alpha#185` | platform_field, ledger_mismatch | `-1*Rank(Abs($close-Ref($close,1)),1)*Corr($close,$volume,10)` | `-1 * rank(abs(close - delay(close, 1))) * correlation(close, volume, 1` |
| `HM:国泰君安191 Alpha#186` | platform_field, ledger_mismatch | `Mean($low-Ref($low,1),20)+Mean($high-Ref($high,1),20)` | `ts_mean(low-delay(low,1),20)+ts_mean(high-delay(high,1),20)` |
| `HM:国泰君安191 Alpha#189` | platform_field, ledger_mismatch | `Mean(Abs($close-Mean($close,6)),6)` | `ts_mean(abs(close-ts_mean(close,6)),6)` |
| `HM:国泰君安191 Alpha#190` | platform_field, ledger_mismatch | `Log((Mean($close/Ref($close,1)-1>0,20)+1e-12)/(Mean($close/Ref($close,` | `log((ts_mean(close/delay(close,1)-1>0,20)+1e-12)/(ts_mean(close/delay(` |
| `HM:国泰君安191 Alpha#191` | platform_field, ledger_mismatch | `Rank(Corr(Mean($volume,20),$low,5)+(($high+$low)/2)-$close, 1)` | `rank(correlation(ts_mean(volume, 20), low, 5) + (high + low) / 2 - clo` |
| `HM:5日简单移动平均（MA）` | platform_field, ledger_mismatch | `Mean($close, 5)` | `ts_mean(close, 5)` |
| `HM:10日简单移动平均（MA）` | platform_field, ledger_mismatch | `Mean($close, 10)` | `ts_mean(close, 10)` |
| `HM:20日简单移动平均（MA）` | platform_field, ledger_mismatch | `Mean($close, 20)` | `ts_mean(close, 20)` |
| `HM:60日简单移动平均（MA）` | platform_field, ledger_mismatch | `Mean($close, 60)` | `ts_mean(close, 60)` |
| `HM:10日平均真实波幅（ATR）` | platform_field, indicator, ledger_mismatch | `ATR($close, $high, $low, 10)` | `(ts_mean(max(max(high - low, abs(high - delay(close, 1))), abs(low - d` |
| `HM:14日平均真实波幅（ATR）` | platform_field, indicator, ledger_mismatch | `ATR($close, $high, $low, 14)` | `(ts_mean(max(max(high - low, abs(high - delay(close, 1))), abs(low - d` |
| `HM:20日平均真实波幅（ATR）` | platform_field, indicator, ledger_mismatch | `ATR($close, $high, $low, 20)` | `(ts_mean(max(max(high - low, abs(high - delay(close, 1))), abs(low - d` |
| `HM:60日平均真实波幅（ATR）` | platform_field, indicator, ledger_mismatch | `ATR($close, $high, $low, 60)` | `(ts_mean(max(max(high - low, abs(high - delay(close, 1))), abs(low - d` |
| `HM:6日相对强弱指标（RSI）` | platform_field, indicator, ledger_mismatch | `RSI($close, 6)` | `(sma(max(close - delay(close, 1), 0), 6, 1) / sma(abs(close - delay(cl` |
| `HM:12日相对强弱指标（RSI）` | platform_field, indicator, ledger_mismatch | `RSI($close, 12)` | `(sma(max(close - delay(close, 1), 0), 12, 1) / sma(abs(close - delay(c` |
| `HM:14日相对强弱指标（RSI）（通达信经典技术指标体系）` | platform_field, indicator, ledger_mismatch | `RSI($close, 14)` | `(sma(max(close - delay(close, 1), 0), 14, 1) / sma(abs(close - delay(c` |
| `HM:24日相对强弱指标（RSI）` | platform_field, indicator, ledger_mismatch | `RSI($close, 24)` | `(sma(max(close - delay(close, 1), 0), 24, 1) / sma(abs(close - delay(c` |
| `HM:6日乖离率（BIAS）` | platform_field, indicator, ledger_mismatch | `BIAS($close, 6)` | `((close - ts_mean(close, 6)) / ts_mean(close, 6) * 100)` |
| `HM:12日乖离率（BIAS）` | platform_field, indicator, ledger_mismatch | `BIAS($close, 12)` | `((close - ts_mean(close, 12)) / ts_mean(close, 12) * 100)` |
| `HM:24日乖离率（BIAS）` | platform_field, indicator, ledger_mismatch | `BIAS($close, 24)` | `((close - ts_mean(close, 24)) / ts_mean(close, 24) * 100)` |
| `HM:多空指数（BBI）` | platform_field, indicator, ledger_mismatch | `BBI($close, 3, 6, 12, 24)` | `((ts_mean(close, 3) + ts_mean(close, 6) + ts_mean(close, 12) + ts_mean` |
| `HM:6日威廉指标（WR）` | platform_field, indicator, ledger_mismatch | `WR($close, $high, $low, 6)` | `((ts_max(high, 6) - close) / (ts_max(high, 6) - ts_min(low, 6)) * 100)` |
| `HM:10日威廉指标（WR）` | platform_field, indicator, ledger_mismatch | `WR($close, $high, $low, 10)` | `((ts_max(high, 10) - close) / (ts_max(high, 10) - ts_min(low, 10)) * 1` |
| `HM:14日商品通道指标（CCI）` | platform_field, indicator, ledger_mismatch | `CCI($close, $high, $low, 14)` | `((((high + low + close) / 3) - ts_mean(((high + low + close) / 3), 14)` |
| `HM:20日商品通道指标（CCI）` | platform_field, indicator, ledger_mismatch | `CCI($close, $high, $low, 20)` | `((((high + low + close) / 3) - ts_mean(((high + low + close) / 3), 20)` |
| `HM:14日上升动向线（PDI，6日平滑）` | platform_field, indicator, ledger_mismatch | `PDI($close, $high, $low, 14, 6)` | `(ts_sum(if_else((high - delay(high, 1)) > 0, if_else((high - delay(hig` |
| `HM:14日下降动向线（MDI，6日平滑）` | platform_field, indicator, ledger_mismatch | `MDI($close, $high, $low, 14, 6)` | `(ts_sum(if_else((delay(low, 1) - low) > 0, if_else((delay(low, 1) - lo` |
| `HM:14日平均动向指数（ADX，6日平滑）` | platform_field, indicator, ledger_mismatch | `ADX($close, $high, $low, 14, 6)` | `(ts_mean(abs((ts_sum(if_else((delay(low, 1) - low) > 0, if_else((delay` |
| `HM:14日动向评估指数（ADXR，6日平滑）` | platform_field, indicator, ledger_mismatch | `ADXR($close, $high, $low, 14, 6)` | `(((ts_mean(abs((ts_sum(if_else((delay(low, 1) - low) > 0, if_else((del` |
| `HM:7日上升动向线（PDI，3日平滑）` | platform_field, indicator, ledger_mismatch | `PDI($close, $high, $low, 7, 3)` | `(ts_sum(if_else((high - delay(high, 1)) > 0, if_else((high - delay(hig` |
| `HM:7日下降动向线（MDI，3日平滑）` | platform_field, indicator, ledger_mismatch | `MDI($close, $high, $low, 7, 3)` | `(ts_sum(if_else((delay(low, 1) - low) > 0, if_else((delay(low, 1) - lo` |
| `HM:7日平均动向指数（ADX，3日平滑）` | platform_field, indicator, ledger_mismatch | `ADX($close, $high, $low, 7, 3)` | `(ts_mean(abs((ts_sum(if_else((delay(low, 1) - low) > 0, if_else((delay` |
| `HM:7日动向评估指数（ADXR，3日平滑）` | platform_field, indicator, ledger_mismatch | `ADXR($close, $high, $low, 7, 3)` | `(((ts_mean(abs((ts_sum(if_else((delay(low, 1) - low) > 0, if_else((del` |
| `HM:20日布林带上轨（中轨+2倍标准差）` | platform_field, indicator, ledger_mismatch | `BOLL_UP($close, 20, 2.0)` | `(ts_mean(close, 20) + 2 * ts_std(close, 20))` |
| `HM:20日布林带下轨（中轨-2倍标准差）` | platform_field, indicator, ledger_mismatch | `BOLL_DN($close, 20, 2.0)` | `(ts_mean(close, 20) - 2 * ts_std(close, 20))` |
| `HM:26日布林带上轨（中轨+2倍标准差）` | platform_field, indicator, ledger_mismatch | `BOLL_UP($close, 26, 2.0)` | `(ts_mean(close, 26) + 2 * ts_std(close, 26))` |
| `HM:26日布林带下轨（中轨-2倍标准差）` | platform_field, indicator, ledger_mismatch | `BOLL_DN($close, 26, 2.0)` | `(ts_mean(close, 26) - 2 * ts_std(close, 26))` |
| `HM:12日心理线（PSY）` | platform_field, indicator, ledger_mismatch | `PSY($close, 12)` | `(ts_sum(greater(close, delay(close, 1)), 12) / 12 * 100)` |
| `HM:PSY(12) 的 6日移动平均` | platform_field, indicator, ledger_mismatch | `PSYMA($close, 12, 6)` | `(ts_mean(ts_sum(greater(close, delay(close, 1)), 12) / 12 * 100, 6))` |
| `HM:20日心理线（PSY）` | platform_field, indicator, ledger_mismatch | `PSY($close, 20)` | `(ts_sum(greater(close, delay(close, 1)), 20) / 20 * 100)` |
| `HM:PSY(20) 的 10日移动平均` | platform_field, indicator, ledger_mismatch | `PSYMA($close, 20, 10)` | `(ts_mean(ts_sum(greater(close, delay(close, 1)), 20) / 20 * 100, 10))` |
| `HM:12日变动率（ROC）` | platform_field, indicator, ledger_mismatch | `ROC($close, 12)` | `((close - delay(close, 12)) / delay(close, 12) * 100)` |
| `HM:ROC(12) 的 6日移动平均` | platform_field, indicator, ledger_mismatch | `MAROC($close, 12, 6)` | `(ts_mean((close - delay(close, 12)) / delay(close, 12) * 100, 6))` |
| `HM:12日三重指数平滑均线（TRIX）` | platform_field, indicator, ledger_mismatch | `TRIX($close, 12)` | `((ema(ema(ema(close, 12), 12), 12)) - delay((ema(ema(ema(close, 12), 1` |
| `HM:TRIX(12) 的 20日移动平均` | platform_field, indicator, ledger_mismatch | `TRMA($close, 12, 20)` | `(ts_mean((ema(ema(ema(close, 12), 12), 12)) - delay((ema(ema(ema(close` |
| `HM:9日三重指数平滑均线（TRIX）` | platform_field, indicator, ledger_mismatch | `TRIX($close, 9)` | `((ema(ema(ema(close, 9), 9), 9)) - delay((ema(ema(ema(close, 9), 9), 9` |
| `HM:TRIX(9) 的 15日移动平均` | platform_field, indicator, ledger_mismatch | `TRMA($close, 9, 15)` | `(ts_mean((ema(ema(ema(close, 9), 9), 9)) - delay((ema(ema(ema(close, 9` |
| `HM:20日中间意愿指标（CR）` | platform_field, indicator, ledger_mismatch | `CR($close, $high, $low, 20)` | `(ts_sum(max(high - delay(((high + low) / 2), 1), 0), 20) / ts_sum(max(` |
| `HM:26日中间意愿指标（CR）` | platform_field, indicator, ledger_mismatch | `CR($close, $high, $low, 26)` | `(ts_sum(max(high - delay(((high + low) / 2), 1), 0), 26) / ts_sum(max(` |
| `HM:26日人气指标（AR）` | platform_field, indicator, ledger_mismatch | `AR($open, $close, $high, $low, 26)` | `(ts_sum(high - open, 26) / ts_sum(open - low, 26) * 100)` |
| `HM:能量潮（OBV）` | platform_field, indicator, ledger_mismatch | `OBV($close, $volume)` | `(cum_sum(if_else(close > delay(close, 1), volume, if_else(close < dela` |
| `HM:20日唐安奇通道中轨` | platform_field, indicator, ledger_mismatch | `TAQ_MID($high, $low, 20)` | `((ts_max(high, 20) + ts_min(low, 20)) / 2)` |
| `HM:50日唐安奇通道中轨` | platform_field, indicator, ledger_mismatch | `TAQ_MID($high, $low, 50)` | `((ts_max(high, 50) + ts_min(low, 50)) / 2)` |
| `HM:肯特纳通道上轨（中轨+2×ATR）` | platform_field, indicator, ledger_mismatch | `KTN_UP($close, $high, $low, 20, 10)` | `(ts_mean(close, 20) + 10 * ts_mean(max(max(high - low, abs(high - dela` |
| `HM:肯特纳通道下轨（中轨-2×ATR）` | platform_field, indicator, ledger_mismatch | `KTN_DN($close, $high, $low, 20, 10)` | `(ts_mean(close, 20) - 10 * ts_mean(max(max(high - low, abs(high - dela` |
| `HM:14日简易波动指标（EMV）` | platform_field, indicator, ledger_mismatch | `EMV($high, $low, $volume, 14)` | `(ts_mean((((high + low) / 2) - delay(((high + low) / 2), 1)) * (high -` |
| `HM:EMV(14) 的 9日移动平均` | platform_field, indicator, ledger_mismatch | `MAEMV($high, $low, $volume, 14, 9)` | `(ts_mean((((high + low) / 2) - delay(((high + low) / 2), 1)) * (high -` |
| `HM:梅斯线（MASS，9/25）` | platform_field, indicator, ledger_mismatch | `MASS($high, $low, 9, 25)` | `(ts_sum(ema(high - low, 9) / ema(ema(high - low, 9), 9), 25))` |
| `HM:MASS 的 6日移动平均` | platform_field, indicator, ledger_mismatch | `MA_MASS($high, $low, 9, 25, 6)` | `(ts_mean(ts_sum(ema(high - low, 9) / ema(ema(high - low, 9), 9), 25), ` |
| `HM:10日收盘价标准差` | platform_field, indicator, ledger_mismatch | `STD_TDX($close, 10)` | `(ts_std(close, 10, 1))` |
| `HM:20日收盘价标准差` | platform_field, indicator, ledger_mismatch | `STD_TDX($close, 20)` | `(ts_std(close, 20, 1))` |
| `HM:20日ATR相对水平` | platform_field, indicator, ledger_mismatch | `ATR($close, $high, $low, 20)/($close + 1e-12)` | `(ts_mean(max(max(high - low, abs(high - delay(close, 1))), abs(low - d` |
| `HM:布林带带宽` | platform_field, indicator, ledger_mismatch | `(BOLL_UP($close, 20, 2.0)-BOLL_DN($close, 20, 2.0))/(BOLL_MID($close, ` | `((ts_mean(close, 20) + 2 * ts_std(close, 20))-(ts_mean(close, 20) - 2 ` |

## 需复核（665 条）

| 因子 | 规则 | 原文 | 翻译后 |
|---|---|---|---|
| `HM:综合量价因子（16个高频量价合成）` | assignment, chinese | `sum(k=1..16, w_k * f_k)   # f_k 为 16 个高频量价因子，w_k 等权或样本内优化` | `ts_sum(k=1..16, w_k * f_k)   # f_k 为 16 个高频量价因子,w_k 等权或样本内优化` |
| `HM:WorldQuant Alpha#13` | platform_field | `-1 * rank(covariance(rank(CLOSE), rank(VOLUME), 5))` | `-1 * rank(covariance(rank(close), rank(volume), 5))` |
| `HM:WorldQuant Alpha#3` | platform_field | `-1 * correlation(rank(OPEN), rank(VOLUME), 10)` | `-1 * correlation(rank(open), rank(volume), 10)` |
| `HM:WorldQuant Alpha#16` | platform_field | `-1 * rank(covariance(rank(HIGH), rank(VOLUME), 5))` | `-1 * rank(covariance(rank(high), rank(volume), 5))` |
| `HM:WorldQuant Alpha#55` | platform_field | `-1 * correlation(rank((CLOSE - ts_min(LOW, 12)) / (ts_max(HIGH, 12) - ` | `-1 * correlation(rank((close - ts_min(low, 12)) / (ts_max(high, 12) - ` |
| `HM:WorldQuant Alpha#44` | platform_field | `-1 * correlation(HIGH, rank(VOLUME), 5)` | `-1 * correlation(high, rank(volume), 5)` |
| `HM:WorldQuant Alpha#50` | platform_field | `-1 * ts_max(rank(correlation(rank(VOLUME), rank(VWAP), 5)), 5)` | `-1 * ts_max(rank(correlation(rank(volume), rank(vwap), 5)), 5)` |
| `HM:WorldQuant Alpha#27` | ternary | `((0.5 < rank((sum(correlation(rank(volume), rank(vwap), 6), 2) / 2.0))` | `(if_else((0.5 < rank((ts_sum(correlation(rank(volume), rank(vwap), 6),` |
| `HM:WorldQuant Alpha#24` | assignment, ternary, logical | `((((delta((sum(close, 100) / 100), 100) / delay(close, 100)) < 0.05) /` | `(if_else((max(((delta((ts_sum(close, 100) / 100), 100) / delay(close, ` |
| `HM:WorldQuant Alpha#84` | fuzzy_window | `SignedPower(Ts_Rank((vwap - ts_max(vwap, 15.3217)), 20.7127), delta(cl` | `signedpower(ts_rank(vwap - ts_max(vwap, 15), 21), delta(close, 5))` |
| `HM:WorldQuant Alpha#23` | ternary | `(((sum(high, 20) / 20) < high) ? (-1 * delta(high, 2)) : 0)` | `(if_else(((ts_sum(high, 20) / 20) < high),(-1 * delta(high, 2)),0))` |
| `HM:同行相对现金盈利 PR-CP` | assignment | `(cfo_ttm + rd_ttm) / ta - industry_median((cfo_ttm + rd_ttm) / ta, pee` | `(cfo_ttm + rd_ttm) / ta - industry_median((cfo_ttm + rd_ttm) / ta, pee` |
| `HM:总量净股票发行 NSI` | chinese | `ts_sum(net_issuance, 252) / cap  # 全市场口径，时间序列信号` | `ts_sum(net_issuance, 252) / cap  # 全市场口径,时间序列信号` |
| `HM:WorldQuant Alpha#1` | ternary | `(rank(Ts_ArgMax(SignedPower(((returns < 0) ? stddev(returns, 20) : clo` | `(rank(ts_argmax(signedpower((if_else((returns < 0),stddev(returns, 20)` |
| `HM:WorldQuant Alpha#9` | ternary | `((0 < ts_min(delta(close, 1), 5)) ? delta(close, 1) : ((ts_max(delta(c` | `(if_else((0 < ts_min(delta(close, 1), 5)),delta(close, 1),(if_else((ts` |
| `HM:WorldQuant Alpha#10` | ternary | `rank(((0 < ts_min(delta(close, 1), 4)) ? delta(close, 1) : ((ts_max(de` | `rank((if_else((0 < ts_min(delta(close, 1), 4)),delta(close, 1),(if_els` |
| `HM:WorldQuant Alpha#33` | power | `rank((-1 * ((1 - (open / close))^1)))` | `rank((-1 * (pow((1 - (open / close)),1))))` |
| `HM:WorldQuant Alpha#41` | power | `((high * low)^0.5 - vwap)` | `(pow((high * low),0.5) - vwap)` |
| `HM:WorldQuant Alpha#46` | ternary | `((0.25 < (((delay(close, 20) - delay(close, 10)) / 10) - ((delay(close` | `(if_else((0.25 < (((delay(close, 20) - delay(close, 10)) / 10) - ((del` |
| `HM:WorldQuant Alpha#49` | ternary | `(((((delay(close, 20) - delay(close, 10)) / 10) - ((delay(close, 10) -` | `(if_else(((((delay(close, 20) - delay(close, 10)) / 10) - ((delay(clos` |
| `HM:WorldQuant Alpha#51` | ternary | `(((((delay(close, 20) - delay(close, 10)) / 10) - ((delay(close, 10) -` | `(if_else(((((delay(close, 20) - delay(close, 10)) / 10) - ((delay(clos` |
| `HM:WorldQuant Alpha#54` | power | `((-1 * ((low - close) * (open^5))) / ((low - high) * (close^5)))` | `((-1 * ((low - close) * (pow(open,5)))) / ((low - high) * (pow(close,5` |
| `HM:WorldQuant Alpha#63` | fuzzy_window, platform_field | `((rank(decay_linear(delta(IndNeutralize(close, IndClass.industry), 2.2` | `(rank(decay_linear(delta(neutralize(close, industry), 2), 8)) - rank(d` |
| `HM:WorldQuant Alpha#66` | fuzzy_window | `((rank(decay_linear(delta(vwap, 3.51013), 7.23052)) + Ts_Rank(decay_li` | `(rank(decay_linear(delta(vwap, 4), 7)) + ts_rank(decay_linear((low * 0` |
| `HM:WorldQuant Alpha#70` | fuzzy_window, power, platform_field | `((rank(delta(vwap, 1.29456))^Ts_Rank(correlation(IndNeutralize(close, ` | `pow(rank(delta(vwap, 1)), ts_rank(correlation(neutralize(close, indust` |
| `HM:国泰君安191 Alpha#002` | platform_field | `-1*Delta((($close-$low)-($high-$close))/($high-$low+1e-12), 1)` | `-1*delta(((close-low)-(high-close))/(high-low+1e-12), 1)` |
| `HM:国泰君安191 Alpha#003` | platform_field | `Sum(If($close>Ref($close,1), $close-Less($low,Ref($close,1)), If($clos` | `ts_sum(If(close>delay(close,1), close-less(low,delay(close,1)), If(clo` |
| `HM:国泰君安191 Alpha#005` | rank_window, platform_field | `-1*Max(Corr(Rank($volume,5), Rank($high,5), 5), 3)` | `-1 * max(correlation(ts_rank(volume, 5), ts_rank(high, 5), 5), 3)` |
| `HM:国泰君安191 Alpha#009` | platform_field | `SMA((($high+$low)/2-(Ref($high,1)+Ref($low,1))/2)*($high-$low)/($volum` | `sma(((high+low)/2-(delay(high,1)+delay(low,1))/2)*(high-low)/(volume+1` |
| `HM:国泰君安191 Alpha#011` | platform_field | `Sum((($close-$low)-($high-$close))/($high-$low+1e-12)*$volume, 6)` | `ts_sum(((close-low)-(high-close))/(high-low+1e-12)*volume, 6)` |
| `HM:国泰君安191 Alpha#013` | platform_field | `Power($high*$low, 0.5)-$vwap` | `power(high*low, 0.5)-vwap` |
| `HM:国泰君安191 Alpha#014` | platform_field | `Delta($close, 5)` | `delta(close, 5)` |
| `HM:国泰君安191 Alpha#015` | platform_field | `$open/Ref($close,1)-1` | `open/delay(close,1)-1` |
| `HM:国泰君安191 Alpha#018` | platform_field | `$close/Ref($close, 5)` | `close/delay(close, 5)` |
| `HM:国泰君安191 Alpha#019` | platform_field | `If($close<Ref($close,5), ($close-Ref($close,5))/Ref($close,5), If($clo` | `If(close<delay(close,5), (close-delay(close,5))/delay(close,5), If(clo` |
| `HM:国泰君安191 Alpha#020` | platform_field | `($close-Ref($close,6))/Ref($close,6)*100` | `(close-delay(close,6))/delay(close,6)*100` |
| `HM:国泰君安191 Alpha#023` | platform_field | `SMA(If($close>Ref($close,1), Std($close,20), 0), 20, 1)/(SMA(If($close` | `sma(If(close>delay(close,1), ts_std(close,20), 0), 20, 1)/(sma(If(clos` |
| `HM:国泰君安191 Alpha#024` | platform_field | `SMA(Delta($close,5), 5, 1)` | `sma(delta(close,5), 5, 1)` |
| `HM:国泰君安191 Alpha#027` | platform_field | `WMA(($close-Ref($close,3))/Ref($close,3)*100+($close-Ref($close,6))/Re` | `wma((close-delay(close,3))/delay(close,3)*100+(close-delay(close,6))/d` |
| `HM:国泰君安191 Alpha#028` | platform_field | `3*SMA(($close-Min($low,9))/(Max($high,9)-Min($low,9)+1e-12)*100,3,1)-2` | `3*sma((close-min(low,9))/(max(high,9)-min(low,9)+1e-12)*100,3,1)-2*sma` |
| `HM:国泰君安191 Alpha#029` | platform_field | `($close-Ref($close,6))/Ref($close,6)*$volume` | `(close-delay(close,6))/delay(close,6)*volume` |
| `HM:国泰君安191 Alpha#030` | platform_field | `WMA(($close/Ref($close,1)-1)*100, 2)` | `wma((close/delay(close,1)-1)*100, 2)` |
| `HM:国泰君安191 Alpha#033` | platform_field | `-1*Min($low,5)+Ref(Min($low,5),5)` | `-1*min(low,5)+delay(min(low,5),5)` |
| `HM:国泰君安191 Alpha#035` | platform_field | `($open-Ref($close,1))/Ref($close,1)*$volume` | `(open-delay(close,1))/delay(close,1)*volume` |
| `HM:国泰君安191 Alpha#040` | platform_field | `Sum(If($close>Ref($close,1), $volume, 0), 26)/(Sum(If($close<=Ref($clo` | `ts_sum(If(close>delay(close,1), volume, 0), 26)/(ts_sum(If(close<=dela` |
| `HM:国泰君安191 Alpha#043` | platform_field | `Sum(If($close>Ref($close,1), $volume, If($close<Ref($close,1), -$volum` | `ts_sum(If(close>delay(close,1), volume, If(close<delay(close,1), -volu` |
| `HM:国泰君安191 Alpha#047` | platform_field | `SMA((Max($high,6)-$close)/(Max($high,6)-Min($low,6)+1e-12)*100, 9, 1)` | `sma((max(high,6)-close)/(max(high,6)-min(low,6)+1e-12)*100, 9, 1)` |
| `HM:国泰君安191 Alpha#049` | platform_field | `Sum(If($high+$low>=Ref($high,1)+Ref($low,1), 0, Greater(Abs($high-Ref(` | `ts_sum(If(high+low>=delay(high,1)+delay(low,1), 0, greater(abs(high-de` |
| `HM:国泰君安191 Alpha#052` | platform_field | `Sum(Greater($high-Ref(($high+$low+$close)/3,1),0),26)/(Sum(Greater(Ref` | `ts_sum(greater(high-delay((high+low+close)/3,1),0),26)/(ts_sum(greater` |
| `HM:国泰君安191 Alpha#057` | platform_field | `SMA(($close-Min($low,9))/(Max($high,9)-Min($low,9)+1e-12)*100, 3, 1)` | `sma((close-min(low,9))/(max(high,9)-min(low,9)+1e-12)*100, 3, 1)` |
| `HM:国泰君安191 Alpha#059` | platform_field | `Sum(If($close>Ref($close,1), $volume, If($close<Ref($close,1), -$volum` | `ts_sum(If(close>delay(close,1), volume, If(close<delay(close,1), -volu` |
| `HM:国泰君安191 Alpha#060` | platform_field | `Sum((($close-$low)-($high-$close))/($high-$low+1e-12)*$volume, 20)` | `ts_sum(((close-low)-(high-close))/(high-low+1e-12)*volume, 20)` |
| `HM:国泰君安191 Alpha#063` | platform_field | `SMA(Greater($close-Ref($close,1),0),6,1)/(SMA(Abs($close-Ref($close,1)` | `sma(greater(close-delay(close,1),0),6,1)/(sma(abs(close-delay(close,1)` |
| `HM:国泰君安191 Alpha#064` | platform_field | `SMA(Greater($close-Ref($close,1),0),12,1)/(SMA(Abs($close-Ref($close,1` | `sma(greater(close-delay(close,1),0),12,1)/(sma(abs(close-delay(close,1` |
| `HM:国泰君安191 Alpha#067` | platform_field | `SMA(Greater($close-Ref($close,1),0),24,1)/(SMA(Abs($close-Ref($close,1` | `sma(greater(close-delay(close,1),0),24,1)/(sma(abs(close-delay(close,1` |
| `HM:国泰君安191 Alpha#068` | platform_field | `SMA((($high+$low)/2-(Ref($high,1)+Ref($low,1))/2)*($high-$low)/($volum` | `sma(((high+low)/2-(delay(high,1)+delay(low,1))/2)*(high-low)/(volume+1` |
| `HM:国泰君安191 Alpha#072` | platform_field | `WMA((Max($high,6)-$close)/(Max($high,6)-Min($low,6)+1e-12)*100, 15)` | `wma((max(high,6)-close)/(max(high,6)-min(low,6)+1e-12)*100, 15)` |
| `HM:国泰君安191 Alpha#078` | platform_field | `($high+$low+$close)/3*$volume` | `(high+low+close)/3*volume` |
| `HM:国泰君安191 Alpha#080` | platform_field | `($volume-Ref($volume,1))/Ref($volume,1)*100` | `(volume-delay(volume,1))/delay(volume,1)*100` |
| `HM:国泰君安191 Alpha#081` | platform_field | `SMA($volume, 10, 1)` | `sma(volume, 10, 1)` |
| `HM:国泰君安191 Alpha#082` | platform_field | `SMA($high,10,1)/(SMA($low,10,1)+1e-12)*100` | `sma(high,10,1)/(sma(low,10,1)+1e-12)*100` |
| `HM:国泰君安191 Alpha#086` | platform_field | `(Ref($close,20)-Ref($close,10))/10-(Ref($close,10)-$close)/10` | `(delay(close,20)-delay(close,10))/10-(delay(close,10)-close)/10` |
| `HM:国泰君安191 Alpha#088` | platform_field | `($close-Ref($close,20))/Ref($close,20)*100` | `(close-delay(close,20))/delay(close,20)*100` |
| `HM:国泰君安191 Alpha#089` | platform_field | `2*SMA($close,13,2)-SMA($close,27,2)` | `2*sma(close,13,2)-sma(close,27,2)` |
| `HM:国泰君安191 Alpha#090` | platform_field | `($close-Ref($close,5))/Ref($close,5)*100` | `(close-delay(close,5))/delay(close,5)*100` |
| `HM:国泰君安191 Alpha#097` | platform_field | `Std($volume, 10)` | `ts_std(volume, 10)` |
| `HM:国泰君安191 Alpha#100` | platform_field | `Std($volume, 20)` | `ts_std(volume, 20)` |
| `HM:国泰君安191 Alpha#101` | platform_field | `($close-$open)/($high-$low+1e-12)*$volume` | `(close-open)/(high-low+1e-12)*volume` |
| `HM:国泰君安191 Alpha#103` | platform_field | `(20-($high-$low)/(Std($close,20)+1e-12))*100` | `(20-(high-low)/(ts_std(close,20)+1e-12))*100` |
| `HM:国泰君安191 Alpha#106` | platform_field | `Delta($close, 20)` | `delta(close, 20)` |
| `HM:国泰君安191 Alpha#109` | platform_field | `SMA($high-$low,10,2)/SMA(SMA($high-$low,10,2),10,2)` | `sma(high-low,10,2)/sma(sma(high-low,10,2),10,2)` |
| `HM:国泰君安191 Alpha#110` | platform_field | `Sum(Greater($high-Ref($close,1),0),20)/(Sum(Greater(Ref($close,1)-$low` | `ts_sum(greater(high-delay(close,1),0),20)/(ts_sum(greater(delay(close,` |
| `HM:国泰君安191 Alpha#111` | platform_field | `SMA($volume*(($close-$low)-($high-$close))/($high-$low+1e-12),11,2)-SM` | `sma(volume*((close-low)-(high-close))/(high-low+1e-12),11,2)-sma(volum` |
| `HM:国泰君安191 Alpha#112` | platform_field | `(Sum(If($close>Ref($close,1),$volume,0),12)-Sum(If($close<Ref($close,1` | `(ts_sum(If(close>delay(close,1),volume,0),12)-ts_sum(If(close<delay(cl` |
| `HM:国泰君安191 Alpha#116` | platform_field | `Slope($close, 20)/$close` | `slope(close, 20)/close` |
| `HM:国泰君安191 Alpha#117` | rank_window, platform_field | `Rank($volume,32)*(1-Rank($close+$high-$low,16))*(1-Rank($close/Ref($cl` | `ts_rank(volume, 32) * (1 - ts_rank(close + high - low, 16)) * (1 - ts_` |
| `HM:国泰君安191 Alpha#118` | platform_field | `Sum($high-$open,20)/(Sum($open-$low,20)+1e-12)*100` | `ts_sum(high-open,20)/(ts_sum(open-low,20)+1e-12)*100` |
| `HM:国泰君安191 Alpha#122` | platform_field | `SMA(SMA(Log($close),13,2)-SMA(Log($close),27,2),2,1)` | `sma(sma(log(close),13,2)-sma(log(close),27,2),2,1)` |
| `HM:国泰君安191 Alpha#126` | platform_field | `($close+$high+$low)/3` | `(close+high+low)/3` |
| `HM:国泰君安191 Alpha#127` | platform_field | `Power(Power(100*($close-Max($close,12))/(Max($close,12)+1e-12), 2), 0.` | `power(power(100*(close-max(close,12))/(max(close,12)+1e-12), 2), 0.5)` |
| `HM:国泰君安191 Alpha#128` | platform_field | `100-(100/(1+Sum(If(($high+$low+$close)>Ref(($high+$low+$close),1),Grea` | `100-(100/(1+ts_sum(If((high+low+close)>delay((high+low+close),1),great` |
| `HM:国泰君安191 Alpha#129` | platform_field | `Sum(If($close<Ref($close,1), Abs($close-Ref($close,1)), 0), 12)` | `ts_sum(If(close<delay(close,1), abs(close-delay(close,1)), 0), 12)` |
| `HM:国泰君安191 Alpha#134` | platform_field | `($close-Ref($close,12))/Ref($close,12)*$volume` | `(close-delay(close,12))/delay(close,12)*volume` |
| `HM:国泰君安191 Alpha#135` | platform_field | `SMA(Ref($close/Ref($close,20),1),20,1)` | `sma(delay(close/delay(close,20),1),20,1)` |
| `HM:国泰君安191 Alpha#150` | platform_field | `($close+$high+$low)/3*$volume` | `(close+high+low)/3*volume` |
| `HM:国泰君安191 Alpha#151` | platform_field | `SMA(Delta($close,20), 20, 1)` | `sma(delta(close,20), 20, 1)` |
| `HM:国泰君安191 Alpha#155` | platform_field | `SMA($volume,13,2)-SMA($volume,27,2)` | `sma(volume,13,2)-sma(volume,27,2)` |
| `HM:国泰君安191 Alpha#158` | platform_field | `($high-$low)/$close` | `(high-low)/close` |
| `HM:国泰君安191 Alpha#162` | platform_field | `(SMA(Greater($close-Ref($close,1),0),12,1)/(SMA(Abs($close-Ref($close,` | `(sma(greater(close-delay(close,1),0),12,1)/(sma(abs(close-delay(close,` |
| `HM:国泰君安191 Alpha#164` | platform_field | `SMA(If($close>Ref($close,1), 1/($close-Ref($close,1)+1e-12), 1-Less(1,` | `sma(If(close>delay(close,1), 1/(close-delay(close,1)+1e-12), 1-less(1,` |
| `HM:国泰君安191 Alpha#167` | platform_field | `Sum(Greater($close-Ref($close,1),0), 12)` | `ts_sum(greater(close-delay(close,1),0), 12)` |
| `HM:国泰君安191 Alpha#173` | platform_field | `3*SMA($close,13,2)-2*SMA(SMA($close,13,2),3,1)` | `3*sma(close,13,2)-2*sma(sma(close,13,2),3,1)` |
| `HM:国泰君安191 Alpha#174` | platform_field | `SMA(If($close<Ref($close,1), Std($close,20), 0), 20, 1)` | `sma(If(close<delay(close,1), ts_std(close,20), 0), 20, 1)` |
| `HM:国泰君安191 Alpha#178` | platform_field | `($close-Ref($close,1))/Ref($close,1)*$volume` | `(close-delay(close,1))/delay(close,1)*volume` |
| `HM:国泰君安191 Alpha#187` | platform_field | `Sum(If($open>Ref($open,1), 0, Greater($open-Ref($open,1),Abs($open-Ref` | `ts_sum(If(open>delay(open,1), 0, greater(open-delay(open,1),abs(open-d` |
| `HM:国泰君安191 Alpha#188` | platform_field | `($high-$low-SMA($high-$low,11,2))/(SMA($high-$low,11,2)+1e-12)*100` | `(high-low-sma(high-low,11,2))/(sma(high-low,11,2)+1e-12)*100` |
| `HM:5日指数移动平均（EMA）` | platform_field | `EMA($close, 5)` | `ema(close, 5)` |
| `HM:10日指数移动平均（EMA）` | platform_field | `EMA($close, 10)` | `ema(close, 10)` |
| `HM:12日指数移动平均（EMA）` | platform_field | `EMA($close, 12)` | `ema(close, 12)` |
| `HM:20日指数移动平均（EMA）` | platform_field | `EMA($close, 20)` | `ema(close, 20)` |
| `HM:26日指数移动平均（EMA）` | platform_field | `EMA($close, 26)` | `ema(close, 26)` |
| `HM:50日指数移动平均（EMA）` | platform_field | `EMA($close, 50)` | `ema(close, 50)` |
| `HM:60日指数移动平均（EMA）` | platform_field | `EMA($close, 60)` | `ema(close, 60)` |
| `HM:20日布林带中轨（收盘均线）` | platform_field, indicator | `BOLL_MID($close, 20)` | `(ts_mean(close, 20))` |
| `HM:26日布林带中轨（收盘均线）` | platform_field, indicator | `BOLL_MID($close, 26)` | `(ts_mean(close, 26))` |
| `HM:12日动量（MTM）` | platform_field, indicator | `MTM($close, 12)` | `(close - delay(close, 12))` |
| `HM:MTM(12) 的 6日移动平均` | platform_field, indicator | `MTMMA($close, 12, 6)` | `(ts_mean(close - delay(close, 12), 6))` |
| `HM:20日区间震荡线（DPO，前移10日）` | platform_field, indicator | `DPO($close, 20, 10)` | `(close - delay(ts_mean(close, 20), 10))` |
| `HM:DPO 的 6日移动平均` | platform_field, indicator | `MADPO($close, 20, 10, 6)` | `(ts_mean(close - delay(ts_mean(close, 20), 10), 6))` |
| `HM:20日唐安奇通道上轨` | platform_field, indicator | `TAQ_UP($high, 20)` | `(ts_max(high, 20))` |
| `HM:20日唐安奇通道下轨` | platform_field, indicator | `TAQ_DN($low, 20)` | `(ts_min(low, 20))` |
| `HM:50日唐安奇通道上轨` | platform_field, indicator | `TAQ_UP($high, 50)` | `(ts_max(high, 50))` |
| `HM:50日唐安奇通道下轨` | platform_field, indicator | `TAQ_DN($low, 50)` | `(ts_min(low, 50))` |
| `HM:肯特纳通道中轨（EMA）` | platform_field, indicator | `KTN_MID($close, $high, $low, 20)` | `(ts_mean(close, 20))` |
| `HM:平行线差 DIF（DFMA）` | platform_field, indicator | `DFMA_DIF($close, 10, 50)` | `(ts_mean(close, 10) - ts_mean(close, 50))` |
| `HM:平行线差 DIFMA（DEA）` | platform_field, indicator | `DFMA_DIFMA($close, 10, 50, 10)` | `(ts_mean(ts_mean(close, 10) - ts_mean(close, 50), 10))` |
| `HM:20日EMA横截面百分位` | platform_field | `CsRank(EMA($close, 20))` | `csrank(ema(close, 20))` |
| `HM:20日量价相关合成因子` | platform_field | `Corr($close, $volume, 20)` | `correlation(close, volume, 20)` |
| `HM:日内振幅` | platform_field | `($high-$low)/($open+1e-12)` | `(high-low)/(open+1e-12)` |
| `HM:6日价格变动率（ROC）` | platform_field | `($close-Ref($close,6))/(Ref($close,6)+1e-12)` | `(close-delay(close,6))/(delay(close,6)+1e-12)` |
| `HM:12日价格变动率（ROC）` | platform_field | `($close-Ref($close,12))/(Ref($close,12)+1e-12)` | `(close-delay(close,12))/(delay(close,12)+1e-12)` |
| `HM:20日价格变动率（ROC）` | platform_field | `($close-Ref($close,20))/(Ref($close,20)+1e-12)` | `(close-delay(close,20))/(delay(close,20)+1e-12)` |
| `HM:60日价格变动率（ROC）` | platform_field | `($close-Ref($close,60))/(Ref($close,60)+1e-12)` | `(close-delay(close,60))/(delay(close,60)+1e-12)` |
| `HM:120日价格变动率（ROC）` | platform_field | `($close-Ref($close,120))/(Ref($close,120)+1e-12)` | `(close-delay(close,120))/(delay(close,120)+1e-12)` |
| `HM:近1月累计价格动量` | platform_field | `$close/Ref($close, 20)-1` | `close/delay(close, 20)-1` |
| `HM:近3月累计价格动量` | platform_field | `$close/Ref($close, 60)-1` | `close/delay(close, 60)-1` |
| `HM:近1年累计价格动量` | platform_field | `$close/Ref($close, 250)-1` | `close/delay(close, 250)-1` |
| `HM:多头力道（Bull Power）` | platform_field, indicator | `BullPower($high, $close, 13)` | `(high - ema(close, 13))` |
| `HM:空头力道（Bear Power）` | platform_field, indicator | `BearPower($low, $close, 13)` | `(low - ema(close, 13))` |
| `HM:6日价格线性回归斜率（PLRC）` | platform_field | `Slope($close, 6)/($close+1e-12)` | `slope(close, 6)/(close+1e-12)` |
| `HM:12日价格线性回归斜率（PLRC）` | platform_field | `Slope($close, 12)/($close+1e-12)` | `slope(close, 12)/(close+1e-12)` |
| `HM:24日价格线性回归斜率（PLRC）` | platform_field | `Slope($close, 24)/($close+1e-12)` | `slope(close, 24)/(close+1e-12)` |
| `HM:6日成交额标准差（TVSTD）` | platform_field | `Std($vwap*$volume,6)` | `ts_std(vwap*volume,6)` |
| `HM:20日成交额标准差（TVSTD）` | platform_field | `Std($vwap*$volume,20)` | `ts_std(vwap*volume,20)` |
| `HM:5日成交量EMA（VEMA）` | platform_field | `EMA($volume,5)` | `ema(volume,5)` |
| `HM:10日成交量EMA（VEMA）` | platform_field | `EMA($volume,10)` | `ema(volume,10)` |
| `HM:12日成交量EMA（VEMA）` | platform_field | `EMA($volume,12)` | `ema(volume,12)` |
| `HM:26日成交量EMA（VEMA）` | platform_field | `EMA($volume,26)` | `ema(volume,26)` |
| `HM:成交量MACD DIFF（VDIFF）` | platform_field | `EMA($volume,12)-EMA($volume,26)` | `ema(volume,12)-ema(volume,26)` |
| `HM:成交量MACD DEA（VDEA）` | platform_field | `EMA(EMA($volume,12)-EMA($volume,26),9)` | `ema(ema(volume,12)-ema(volume,26),9)` |
| `HM:成交量MACD（VMACD）` | platform_field | `2*(EMA($volume,12)-EMA($volume,26)-EMA(EMA($volume,12)-EMA($volume,26)` | `2*(ema(volume,12)-ema(volume,26)-ema(ema(volume,12)-ema(volume,26),9))` |
| `HM:6日成交量变动率（VROC）` | platform_field | `($volume-Ref($volume,6))/(Ref($volume,6)+1e-12)` | `(volume-delay(volume,6))/(delay(volume,6)+1e-12)` |
| `HM:12日成交量变动率（VROC）` | platform_field | `($volume-Ref($volume,12))/(Ref($volume,12)+1e-12)` | `(volume-delay(volume,12))/(delay(volume,12)+1e-12)` |
| `HM:威廉变异离散量（WVAD）` | platform_field, indicator | `WVAD($open, $close, $high, $low, $volume, 24)` | `(ts_sum((close - open) / (high - low) * volume, 24))` |
| `HM:WVAD移动平均（MAWVAD）` | platform_field, indicator | `Mean(WVAD($open,$close,$high,$low,$volume,24),6)` | `ts_mean((ts_sum((close - open) / (high - low) * volume, 24)),6)` |
| `HM:10日EMA乖离（EMAC）` | platform_field | `EMA($close,10)/$close-1` | `ema(close,10)/close-1` |
| `HM:12日EMA乖离（EMAC）` | platform_field | `EMA($close,12)/$close-1` | `ema(close,12)/close-1` |
| `HM:20日EMA乖离（EMAC）` | platform_field | `EMA($close,20)/$close-1` | `ema(close,20)/close-1` |
| `HM:26日EMA乖离（EMAC）` | platform_field | `EMA($close,26)/$close-1` | `ema(close,26)/close-1` |
| `HM:120日EMA乖离（EMAC）` | platform_field | `EMA($close,120)/$close-1` | `ema(close,120)/close-1` |
| `HM:双均线差（MACDC）` | platform_field | `(EMA($close,12)-EMA($close,26))/$close` | `(ema(close,12)-ema(close,26))/close` |
| `HM:20日收益率方差` | platform_field | `Variance($close, 20)` | `variance(close, 20)` |
| `HM:20日收益率偏度` | platform_field | `Skewness($close, 20)` | `skewness(close, 20)` |
| `HM:20日收益率峰度` | platform_field | `Kurtosis($close, 20)` | `kurtosis(close, 20)` |
| `HM:60日收益率方差` | platform_field | `Variance($close, 60)` | `variance(close, 60)` |
| `HM:60日收益率偏度` | platform_field | `Skewness($close, 60)` | `skewness(close, 60)` |
| `HM:60日收益率峰度` | platform_field | `Kurtosis($close, 60)` | `kurtosis(close, 60)` |
| `HM:120日收益率方差` | platform_field | `Variance($close, 120)` | `variance(close, 120)` |
| `HM:120日收益率偏度` | platform_field | `Skewness($close, 120)` | `skewness(close, 120)` |
| `HM:120日收益率峰度` | platform_field | `Kurtosis($close, 120)` | `kurtosis(close, 120)` |
| `HM:日收益波动率` | platform_field | `Std($close/Ref($close,1)-1, 20)` | `ts_std(close/delay(close,1)-1, 20)` |
| `HM:历史波动率（Sigma）` | platform_field | `Std($close/Ref($close,1)-1, 120)` | `ts_std(close/delay(close,1)-1, 120)` |
| `HM:残差波动率` | platform_field | `Std($close/Ref($close,1)-1, 60)` | `ts_std(close/delay(close,1)-1, 60)` |
| `HM:月换手率` | platform_field | `Sum($volume, 20)` | `ts_sum(volume, 20)` |
| `HM:贝塔（Beta）` | platform_field | `Slope($close/Ref($close,1)-1, 120)` | `slope(close/delay(close,1)-1, 120)` |
| `HM:K线实体幅度（KMID）` | platform_field | `($close-$open)/$open` | `(close-open)/open` |
| `HM:K线全长幅度（KLEN）` | platform_field | `($high-$low)/$open` | `(high-low)/open` |
| `HM:K线实体占全长比（KMID2）` | platform_field | `($close-$open)/($high-$low+1e-12)` | `(close-open)/(high-low+1e-12)` |
| `HM:K线上影幅度（KUP）` | platform_field | `($high-Greater($open, $close))/$open` | `(high-greater(open, close))/open` |
| `HM:K线上影占全长比（KUP2）` | platform_field | `($high-Greater($open, $close))/($high-$low+1e-12)` | `(high-greater(open, close))/(high-low+1e-12)` |
| `HM:K线下影幅度（KLOW）` | platform_field | `(Less($open, $close)-$low)/$open` | `(less(open, close)-low)/open` |
| `HM:K线下影占全长比（KLOW2）` | platform_field | `(Less($open, $close)-$low)/($high-$low+1e-12)` | `(less(open, close)-low)/(high-low+1e-12)` |
| `HM:K线重心偏移（KSFT）` | platform_field | `(2*$close-$high-$low)/$open` | `(2*close-high-low)/open` |
| `HM:K线重心偏移占全长比（KSFT2）` | platform_field | `(2*$close-$high-$low)/($high-$low+1e-12)` | `(2*close-high-low)/(high-low+1e-12)` |
| `HM:开盘价相对收盘价（OPEN0）` | platform_field | `$open/$close` | `open/close` |
| `HM:最高价相对收盘价（HIGH0）` | platform_field | `$high/$close` | `high/close` |
| `HM:最低价相对收盘价（LOW0）` | platform_field | `$low/$close` | `low/close` |
| `HM:成交均价相对收盘价（VWAP0）` | platform_field | `$vwap/$close` | `vwap/close` |
| `HM:5日前收盘相对现价比` | platform_field | `Ref($close, 5)/$close` | `delay(close, 5)/close` |
| `HM:10日前收盘相对现价比` | platform_field | `Ref($close, 10)/$close` | `delay(close, 10)/close` |
| `HM:20日前收盘相对现价比` | platform_field | `Ref($close, 20)/$close` | `delay(close, 20)/close` |
| `HM:30日前收盘相对现价比` | platform_field | `Ref($close, 30)/$close` | `delay(close, 30)/close` |
| `HM:60日前收盘相对现价比` | platform_field | `Ref($close, 60)/$close` | `delay(close, 60)/close` |
| `HM:5日收盘标准差相对现价` | platform_field | `Std($close, 5)/$close` | `ts_std(close, 5)/close` |
| `HM:10日收盘标准差相对现价` | platform_field | `Std($close, 10)/$close` | `ts_std(close, 10)/close` |
| `HM:20日收盘标准差相对现价` | platform_field | `Std($close, 20)/$close` | `ts_std(close, 20)/close` |
| `HM:30日收盘标准差相对现价` | platform_field | `Std($close, 30)/$close` | `ts_std(close, 30)/close` |
| `HM:60日收盘标准差相对现价` | platform_field | `Std($close, 60)/$close` | `ts_std(close, 60)/close` |
| `HM:5日价格趋势斜率（BETA）` | platform_field | `Slope($close, 5)/$close` | `slope(close, 5)/close` |
| `HM:10日价格趋势斜率（BETA）` | platform_field | `Slope($close, 10)/$close` | `slope(close, 10)/close` |
| `HM:30日价格趋势斜率（BETA）` | platform_field | `Slope($close, 30)/$close` | `slope(close, 30)/close` |
| `HM:60日价格趋势斜率（BETA）` | platform_field | `Slope($close, 60)/$close` | `slope(close, 60)/close` |
| `HM:5日趋势拟合优度（RSQR）` | platform_field | `Rsquare($close, 5)` | `rsquare(close, 5)` |
| `HM:10日趋势拟合优度（RSQR）` | platform_field | `Rsquare($close, 10)` | `rsquare(close, 10)` |
| `HM:20日趋势拟合优度（RSQR）` | platform_field | `Rsquare($close, 20)` | `rsquare(close, 20)` |
| `HM:30日趋势拟合优度（RSQR）` | platform_field | `Rsquare($close, 30)` | `rsquare(close, 30)` |
| `HM:60日趋势拟合优度（RSQR）` | platform_field | `Rsquare($close, 60)` | `rsquare(close, 60)` |
| `HM:5日趋势回归残差（RESI）` | platform_field | `Resi($close, 5)/$close` | `resi(close, 5)/close` |
| `HM:10日趋势回归残差（RESI）` | platform_field | `Resi($close, 10)/$close` | `resi(close, 10)/close` |
| `HM:20日趋势回归残差（RESI）` | platform_field | `Resi($close, 20)/$close` | `resi(close, 20)/close` |
