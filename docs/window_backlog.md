# 窗口 / 参数待确认清单（自动生成）

字典：`/Users/hanmingcui/Desktop/quant_research/site/factor-db/data/dictionary.csv`

编译卡在「窗口/参数」这一步的因子共 **134** 条。分组、原文对照与建议都由机械判据得出，**取整规则与是否新增算子需要拍板**。

## 需要拍板的三件事

1. **模糊小数窗口怎么取整**（37 条，WorldQuant 公开公式的扰动量）：建议四舍五入到最近整数，原值保留在清单里可回溯。
2. **`Rank(x, n)` 怎么落地**（74 条）：与来源原文逐条对照后，`Rank(x, 1)` 对应原文的截面 `RANK(x)`、`Rank(x, n≥2)` 对应原文的 `TSRANK(x, n)`。建议分别映射为 `rank(x)` 与 `ts_rank(x, n)`。
3. **是否新增单变量时间回归算子**（22 条）：来源写 `Slope/Resi/Rsquare(x, n)`，需要对时间轴回归，建议新增 `ts_slope` / `ts_resi` / `ts_rsquare`。

## 分组与建议处置

| 分组 | 条数 | 为什么卡住 | 建议处置 |
|---|---:|---|---|
| rank 多带一个窗口参数 | 74 | 来源写 `Rank(x, n)`；本库 `rank(x)` 只做截面排名，多出的一律报错 | 与来源原文逐条对照后：`Rank(x, 1)` 对应原文的截面 RANK、`Rank(x, n≥2)` 对应原文的 TSRANK(·, n)，建议分别映射为 `rank(x)` 与 `ts_rank(x, n)`（需拍板；结构对不上的逐条回原文） |
| 模糊小数窗口 | 37 | WorldQuant 公开公式里的窗口被扰动成小数（如 2.72412、49.6054），引擎只接受正整数 | 需拍板取整规则；建议四舍五入到最近整数并在报告里保留原值 |
| 对时间回归缺自变量 | 22 | 来源写 `Slope(x, n)` / `Resi(x, n)` / `Rsquare(x, n)`，是 x 对时间轴的回归；本库 `ols_*` 是双变量 | 建议新增单变量时间回归算子 `ts_slope` / `ts_resi` / `ts_rsquare`（等价于自变量取窗口序号） |
| 其它 | 1 | 见下表逐条 | 逐条看 |

## 与来源原文的结构对照

对 `Rank(x, n)` 这一组，逐条把字典写法与来源原文的 `RANK` / `TSRANK` 结构做机械比对：

结构一致 **23** 条、结构对不上 **14** 条、原文表未覆盖或该行提取不完整 **97** 条（原文表 191 条中解析到 130 条，缺行处一律标注未核对，不当成字典写错）。

## rank 多带一个窗口参数（74 条）

> 判据与出处：来源原文（国泰君安《数量化专题93》表 6，文献库存档 PDF）写 `RANK(x)` 单参数（截面）与 `TSRANK(x, n)` 带窗口（时序）；Qlib 的 `Rank(feature, N)` 按它自己的 ops.py 定义是 Rolling Rank（时序百分位）。两者名字相同、语义不同，这正是自动转写必须停下的地方。

这一组每条编译器报的都是同一句「`Rank()` 窗口或参数不匹配：too many positional arguments」，所以下表省掉卡点列。

| 因子 | 字典写法（截断） | 来源原文（截断） | 结构 |
|---|---|---|---|
| `HM:国泰君安191 Alpha#001` | `Rank(-1*Corr(Rank(Delta(Log($volume+1),1),6), ` | `(-1 * CORR(RANK(DELTA(LOG(VOLUME), 1)), RANK((` | 对不上 |
| `HM:国泰君安191 Alpha#005` | `-1*Max(Corr(Rank($volume,5), Rank($high,5), 5)` | `(-1 * TSMAX(CORR(TSRANK(VOLUME, 5), TSRANK(HIG` | 一致 |
| `HM:国泰君安191 Alpha#006` | `-1*Rank(Sign(Delta($open*0.85+$high*0.15, 4)),` | `(RANK(SIGN(DELTA(((OPEN*0.85+(HIGH*0.15))),4))` | 一致 |
| `HM:国泰君安191 Alpha#007` | `(Rank(Max($vwap-$close,3),1)+Rank(Min($vwap-$c` | `((RANK(MAX((VWAP-CLOSE, 3)) + RANK(MIN((VWAP-C` | 一致 |
| `HM:国泰君安191 Alpha#008` | `-1*Rank(Delta((($high+$low)/2)*0.2+$vwap*0.8, ` | `RANK(DELTA(((HIGH+LOW)/2)*0.2)+(VWAP*0.8)), 4)` | 一致 |
| `HM:国泰君安191 Alpha#012` | `Rank($open-Sum($vwap,10)/10,1)*(-1*Rank(Abs($c` | `(RANK((OPEN-(SUM(VWAP, 10/10))))*(-1*(RANK(ABS` | 一致 |
| `HM:国泰君安191 Alpha#016` | `-1*Max(Rank(Corr(Rank($volume,1), Rank($vwap,1` | `(-1 * TSMAX(RANK(CORR(RANK(VOLUME), RANK(VWAP,` | 一致 |
| `HM:国泰君安191 Alpha#017` | `Sign(Rank($vwap-Max($vwap,15),1))*Power(Abs(Ra` | `RANK((VWAP-MAX(VWAP, 15)))^DELTA(CLOSE,5)` | 对不上 |
| `HM:国泰君安191 Alpha#025` | `(-1*Rank(Delta($close,7)*(1-Rank(WMA($volume/M` | `((-1 * RANK((DELTA(CLOSE, 7) * (1 - RANK(DECAY` | 一致 |
| `HM:国泰君安191 Alpha#032` | `-1*Corr($high, Rank($volume,1), 5)` | `(-1 * SUM(RANK(CORR(RANK(HIGH, RANK(VOLUME, 3)` | 对不上 |
| `HM:国泰君安191 Alpha#036` | `Rank(Corr($close,$volume,15),1)*Rank(Delta($cl` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#037` | `-1*Rank(Delta($open,1),1)` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#039` | `Delta($close,7)*(1-Rank(WMA($volume/Mean($volu` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#041` | `-1*Rank(Max(Delta($vwap,3),5),1)` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#042` | `-1*Rank(Std($high,10),1)*Corr($high,$volume,10` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#044` | `Rank(WMA(Corr($low,Mean($volume,10),8),6),4)` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#045` | `-1*Rank(Delta(Mean($close,5),2),1)*Rank(Corr($` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#048` | `-1*Rank(Sign($close-Ref($close,1))+Sign(Ref($c` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#054` | `-1*Rank(Std(Abs($close-$open),1)+($close-$open` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#056` | `-1*Rank(Sum($close/Ref($close,1)-1,10)/Sum(Sum` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#061` | `-1*Rank(Max($vwap-$close,12), 1)` | `(MAX(RANK(DECAYLINEAR(DELTA(VWAP, 1), 12)),RAN` | 对不上 |
| `HM:国泰君安191 Alpha#073` | `-1*Rank(WMA(Corr($close,$volume,10),16),4)` | `((TSRANK(DECAYLINEAR(DECAYLINEAR(CORR((CLOSE, ` | 对不上 |
| `HM:国泰君安191 Alpha#074` | `Rank(Corr(Sum($low*0.35+$vwap*0.65,20),Sum(Mea` | `(RANK(CORR(SUM(((LOW * 0.35) + (VWAP * 0.65)),` | 对不上 |
| `HM:国泰君安191 Alpha#077` | `Less(Rank(WMA(($high+$low)/2+$high-($vwap+$hig` | `MIN(RANK(DECAYLINEAR(((HIGH + LOW) / 2) + HIGH` | 一致 |
| `HM:国泰君安191 Alpha#083` | `-1*Rank(Cov(Rank($high,1),Rank($volume,1),5),1` | `(-1 * RANK(COVIANCE(RANK(HIGH), RANK(VOLUME,5)` | 一致 |
| `HM:国泰君安191 Alpha#085` | `Rank($volume/Mean($volume,20),20)*Rank(-1*Delt` | `(TSRANK((VOLUME/MEAN(VOLUME,20), 20) * TRANK((` | 对不上 |
| `HM:国泰君安191 Alpha#087` | `-1*Rank(WMA(Delta($vwap,4),7),1)` | `((RANK(DECAYLINEAR(DELTA(VWAP, 4), 7)) + TRANK` | 一致 |
| `HM:国泰君安191 Alpha#091` | `-1*Rank(WMA(Delta($close,2),8),1)` | `((RANK((CLOSE-MAX(CLOSE,5)))*RANK(CORR((MEAN(V` | 对不上 |
| `HM:国泰君安191 Alpha#092` | `-1*Rank(WMA(Corr($high,$volume,5),5),1)` | `(MAX(RANK(DECAYLINEAR(DELTA(((CLOSE * 0.35) + ` | 对不上 |
| `HM:国泰君安191 Alpha#093` | `-1*Rank(WMA(Corr(Rank($vwap,1),Rank($volume,1)` | `SUM(((OPEN>=DELAY(OPEN,1)?0:MAX(((OPEN-LOW),(O` | 未核对 |
| `HM:国泰君安191 Alpha#094` | `-1*Rank(WMA(Corr($close,Mean($volume,60),9),14` | `SUM(((CLOSE>DELAY(CLOSE,1)?VOLUME:((CLOSE<DELA` | 未核对 |
| `HM:国泰君安191 Alpha#095` | `-1*Rank(WMA(Corr(Rank($high,1),Rank(Mean($volu` | `STD(AMOUNT,20))` | 未核对 |
| `HM:国泰君安191 Alpha#096` | `-1*Max(Rank(Corr(Rank($vwap,1),Rank($volume,1)` | `SMA(SMA(((CLOSE-TSMIN(LOW,9))/(TSMAX(HIGH,9)-T` | 未核对 |
| `HM:国泰君安191 Alpha#099` | `-1*Rank(Cov(Rank($close,1),Rank($volume,1),5),` | `(-1 * RANK(COVIANCE(RANK(CLOSE), RANK(VOLUME),` | 一致 |
| `HM:国泰君安191 Alpha#104` | `-1*Delta(Corr($high,$volume,5),5)*Rank(Std($cl` | `(-1 * (DELTA(CORR(HIGH, VOLUME, 5), 5) * RANK(` | 一致 |
| `HM:国泰君安191 Alpha#105` | `-1*Corr(Rank($open,1),Rank($volume,1),10)` | `(-1 * CORR(RANK(OPEN), RANK(VOLUME), 10))` | 一致 |
| `HM:国泰君安191 Alpha#107` | `(-1*Rank(Delta($open,1),1))*Rank($open-Ref($cl` | `((( -1 * RANK((OPEN - DELAY(HIGH, 1))))) * RAN` | 一致 |
| `HM:国泰君安191 Alpha#108` | `Sign(Rank($high-Min($high,2),1))*Power(Abs(Ran` | `((RANK((HIGH - MIN(HIGH, 2)))^RANK(CORR((VWAP)` | 对不上 |
| `HM:国泰君安191 Alpha#113` | `-1*Rank(Sum(Ref($close,5),20)/20,1)*Corr($clos` | `(-1 * ((RANK((SUM(DELAY(CLOSE, 5), 20) / 20)) ` | 一致 |
| `HM:国泰君安191 Alpha#115` | `-1*Rank(Corr($high,$volume,30),1)*Rank($high,1` | `(RANK(CORR(((HIGH * 0.9) + (CLOSE * 0.1)), MEA` | 对不上 |
| `HM:国泰君安191 Alpha#117` | `Rank($volume,32)*(1-Rank($close+$high-$low,16)` | `((TSRANK(VOLUME, 32) * (1 - TSRANK(((CLOSE + H` | 一致 |
| `HM:国泰君安191 Alpha#119` | `Rank(WMA(Corr($vwap,Sum(Mean($volume,5),26),5)` | `(RANK(DECAYLINEAR(CORR(VWAP, SUM(MEAN(VOLUME,5` | 一致 |
| `HM:国泰君安191 Alpha#120` | `Rank($vwap-$close,1)/Rank($vwap+$close,1)` | `(RANK((VWAP - CLOSE))/RANK((VWAP + CLOSE)))` | 一致 |
| `HM:国泰君安191 Alpha#121` | `Sign(Rank($vwap-Min($vwap,12),1))*Power(Abs(Ra` | `((RANK((VWAP - MIN(VWAP, 12)))^T STRANK(CORR(T` | 对不上 |
| `HM:国泰君安191 Alpha#123` | `Rank(Corr(Sum(($high+$low)/2,20),Sum(Mean($vol` | `((RANK(CORR(SUM(((HIGH + LOW)/2), 20), SUM(MEA` | 一致 |
| `HM:国泰君安191 Alpha#124` | `($close-$vwap)/WMA(Rank(TsArgmax($close,30),1)` | `(CLOSE - VWAP)/DECAYLINEAR(RANK(TSMAX(CLOSE, 3` | 一致 |
| `HM:国泰君安191 Alpha#125` | `Rank(WMA(Corr($vwap,Mean($volume,17),5),6),1)*` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#130` | `Rank(WMA(Corr(($high+$low)/2,Mean($volume,40),` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#131` | `Sign(Rank(Delta($vwap,1),1))*Power(Abs(Rank(De` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#136` | `-1*Rank(Delta($close/Ref($close,1),3),1)*Corr(` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#137` | `-1*Rank(WMA(Delta($close,2),8),1)*Rank(WMA(Cor` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#138` | `-1*Rank(WMA(Std($low,10),6),1)*Rank(WMA(Corr($` | `((RANK(DECAYLINEAR(DELTA(((LOW * 0.7) + (VWAP ` | 对不上 |
| `HM:国泰君安191 Alpha#139` | `-1*Rank(Delta($close,3),1)*Corr($open,$volume,` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#140` | `Less(Rank(WMA(Rank($open,1)+Rank($low,1)-Rank(` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#141` | `-1*Rank(Corr(Rank($high,1),Rank(Mean($volume,1` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#142` | `-1*Rank(Rank($close,10),1)*Rank(Delta(Delta($c` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#148` | `Rank(Corr($open,Sum(Mean($volume,60),9),9),1)*` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#156` | `-1*Greater(Rank(WMA(Delta($vwap,5),3),1),Rank(` | `(MAX(RANK(DECAYLINEAR(DELTA(VWAP,5,3)),RANK(DE` | 一致 |
| `HM:国泰君安191 Alpha#159` | `-1*Rank($close,1)*Rank(Delta($close,1),1)` | `SMA((CLOSE<=DELAY(CLOSE,1)?STD(CLOSE,20))+0,20` | 未核对 |
| `HM:国泰君安191 Alpha#160` | `Less(Rank(Rank(WMA(-1*Rank(Delta($close,2),1),` | `MEAN(MAX(MAX((HIGH-LOW),ABS(DELAY(CLOSE,1)-HIG` | 未核对 |
| `HM:国泰君安191 Alpha#170` | `Rank(($close/Ref($close,1)-1)*$volume,1)*Rank(` | `(((-1*((LOW-CLOSE)*(OPEN^5))))/(((CLOSE-HIGH)*` | 未核对 |
| `HM:国泰君安191 Alpha#171` | `-1*Rank($low,1)*Rank($open,1)*Rank($high,1)*Ra` | `MEAN(ABS(SUM((LD>0&amp;LD>HD)?LD:0,14)*100/SUM` | 未核对 |
| `HM:国泰君安191 Alpha#176` | `Corr(Rank(($close-Min($low,12))/(Max($high,12)` | `((20-HIGHDAY(HIGH,20))/20)*100` | 未核对 |
| `HM:国泰君安191 Alpha#179` | `Rank(Corr($vwap,$volume,4),1)*Rank(Corr(Rank($` | `((MEAN(VOLUME,20)<VOLUME)?((1-1*TSRANK(ABS(DEL` | 对不上 |
| `HM:国泰君安191 Alpha#184` | `Rank(Corr(Ref($open-$close,1),$close,200),1)+R` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#185` | `-1*Rank(Abs($close-Ref($close,1)),1)*Corr($clo` | `（原文表未覆盖）` | 未核对 |
| `HM:国泰君安191 Alpha#191` | `Rank(Corr(Mean($volume,20),$low,5)+(($high+$lo` | `（原文表未覆盖）` | 未核对 |
| `HM:近1月收益横截面排名` | `PriceRank($close, 20)` | `（原文表未覆盖）` | 未核对 |
| `HM:52周价格区间位置` | `PriceRank($close, 250)` | `（原文表未覆盖）` | 未核对 |
| `HM:5日收盘时序百分位` | `Rank($close, 5)` | `（原文表未覆盖）` | 未核对 |
| `HM:10日收盘时序百分位` | `Rank($close, 10)` | `（原文表未覆盖）` | 未核对 |
| `HM:20日收盘时序百分位` | `Rank($close, 20)` | `（原文表未覆盖）` | 未核对 |
| `HM:30日收盘时序百分位` | `Rank($close, 30)` | `（原文表未覆盖）` | 未核对 |
| `HM:60日收盘时序百分位` | `Rank($close, 60)` | `（原文表未覆盖）` | 未核对 |

## 模糊小数窗口（37 条）

> 判据与出处：来源 factor_set「WorldQuant 101（华泰多因子11 测试）」：公开公式的窗口是扰动量（同一算子在不同条目里写成 2.72412 / 4.79344 / 49.6054），不是真实整数窗口。

| 因子 | 中文名 | 原文公式（截断） | 卡点 | 出处 |
|---|---|---|---|---|
| `HM:WorldQuant Alpha#59` | WorldQuant Alpha#59 | `(-1 * Ts_Rank(decay_linear(correlation(IndNeutralize(((vwap * 0.728317) + (vwap * (1 - 0.728317))), IndClass.i` | correlation() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#69` | WorldQuant Alpha#69 | `((rank(ts_max(delta(IndNeutralize(vwap, IndClass.industry), 2.72412), 4.79344))^Ts_Rank(correlation(((close * ` | delta() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#81` | WorldQuant Alpha#81 | `((rank(Log(product(rank((rank(correlation(vwap, sum(adv10, 49.6054), 8.47743))^4)), 14.9655))) < rank(correlat` | ts_sum() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#88` | WorldQuant Alpha#88 | `min(rank(decay_linear(((rank(open) + rank(low)) - (rank(high) + rank(close))), 8.06882)), Ts_Rank(decay_linear` | decay_linear() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#74` | WorldQuant Alpha#74 | `((rank(correlation(close, sum(adv30, 37.4843), 15.1365)) < rank(correlation(rank(((high * 0.0261661) + (vwap *` | ts_sum() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#84` | WorldQuant Alpha#84 | `SignedPower(Ts_Rank((vwap - ts_max(vwap, 15.3217)), 20.7127), delta(close, 4.96796))` | Ts_Max() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#58` | WorldQuant Alpha#58 | `(-1 * Ts_Rank(decay_linear(correlation(IndNeutralize(vwap, IndClass.sector), volume, 3.92795), 7.89291), 5.503` | correlation() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#62` | WorldQuant Alpha#62 | `((rank(correlation(vwap, sum(adv20, 22.4101), 9.91009)) < rank(((rank(open) + rank(open)) < (rank(((high + low` | ts_sum() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#80` | WorldQuant Alpha#80 | `((rank(Sign(delta(IndNeutralize(((open * 0.868128) + (high * (1 - 0.868128))), IndClass.industry), 4.04545)))^` | delta() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#82` | WorldQuant Alpha#82 | `(min(rank(decay_linear(delta(open, 1.46063), 14.8717)), Ts_Rank(decay_linear(correlation(IndNeutralize(volume,` | delta() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#76` | WorldQuant Alpha#76 | `(max(rank(decay_linear(delta(vwap, 1.24383), 11.8259)), Ts_Rank(decay_linear(Ts_Rank(correlation(IndNeutralize` | delta() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#61` | WorldQuant Alpha#61 | `(rank((vwap - ts_min(vwap, 16.1219))) < rank(correlation(vwap, adv180, 17.9282)))` | Ts_Min() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#63` | WorldQuant Alpha#63 | `((rank(decay_linear(delta(IndNeutralize(close, IndClass.industry), 2.25164), 8.22237)) - rank(decay_linear(cor` | delta() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#64` | WorldQuant Alpha#64 | `((rank(correlation(sum(((open * 0.178404) + (low * (1 - 0.178404))), 12.7054), sum(adv120, 12.7054), 16.6208))` | ts_sum() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#65` | WorldQuant Alpha#65 | `((rank(correlation(((open * 0.00817205) + (vwap * (1 - 0.00817205))), sum(adv60, 8.6911), 6.40374)) < rank((op` | ts_sum() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#66` | WorldQuant Alpha#66 | `((rank(decay_linear(delta(vwap, 3.51013), 7.23052)) + Ts_Rank(decay_linear(((((low * 0.96633) + (low * (1 - 0.` | delta() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#67` | WorldQuant Alpha#67 | `((rank((high - ts_min(high, 2.14593)))^rank(correlation(IndNeutralize(vwap, IndClass.sector), IndNeutralize(ad` | Ts_Min() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#68` | WorldQuant Alpha#68 | `((Ts_Rank(correlation(rank(high), rank(adv15), 8.91644), 13.9333) < rank(delta(((close * 0.518371) + (low * (1` | correlation() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#70` | WorldQuant Alpha#70 | `((rank(delta(vwap, 1.29456))^Ts_Rank(correlation(IndNeutralize(close, IndClass.industry), adv50, 17.8256), 17.` | delta() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#71` | WorldQuant Alpha#71 | `max(Ts_Rank(decay_linear(correlation(Ts_Rank(close, 3.43976), Ts_Rank(adv180, 12.0647), 18.0175), 4.20501), 15` | ts_rank() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#72` | WorldQuant Alpha#72 | `(rank(decay_linear(correlation(((high + low) / 2), adv40, 8.93345), 10.1519)) / rank(decay_linear(correlation(` | correlation() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#75` | WorldQuant Alpha#75 | `(rank(correlation(vwap, volume, 4.24304)) < rank(correlation(rank(low), rank(adv50), 12.4413)))` | correlation() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#77` | WorldQuant Alpha#77 | `min(rank(decay_linear(((((high + low) / 2) + high) - (vwap + high)), 20.0451)), rank(decay_linear(correlation(` | decay_linear() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#78` | WorldQuant Alpha#78 | `(rank(correlation(sum(((low * 0.352233) + (vwap * (1 - 0.352233))), 19.7428), sum(adv40, 19.7428), 6.83313))^r` | ts_sum() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#79` | WorldQuant Alpha#79 | `(rank(delta(IndNeutralize(((close * 0.60733) + (open * (1 - 0.60733))), IndClass.sector), 1.23438)) < rank(cor` | delta() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#85` | WorldQuant Alpha#85 | `(rank(correlation(((high * 0.876703) + (close * (1 - 0.876703))), adv30, 9.61331))^rank(correlation(Ts_Rank(((` | correlation() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#87` | WorldQuant Alpha#87 | `(max(rank(decay_linear(delta(((close * 0.369701) + (vwap * (1 - 0.369701))), 1.91233), 2.65461)), Ts_Rank(deca` | delta() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#89` | WorldQuant Alpha#89 | `(Ts_Rank(decay_linear(correlation(((low * 0.967285) + (low * (1 - 0.967285))), adv10, 6.94279), 5.51607), 3.79` | correlation() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#90` | WorldQuant Alpha#90 | `((rank((close - ts_max(close, 4.66719)))^Ts_Rank(correlation(IndNeutralize(adv40, IndClass.subindustry), low, ` | Ts_Max() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#91` | WorldQuant Alpha#91 | `((Ts_Rank(decay_linear(decay_linear(correlation(IndNeutralize(close, IndClass.industry), volume, 9.74928), 16.` | correlation() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#92` | WorldQuant Alpha#92 | `min(Ts_Rank(decay_linear(((((high + low) / 2) + close) < (low + open)), 14.7221), 18.8683), Ts_Rank(decay_line` | decay_linear() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#93` | WorldQuant Alpha#93 | `(Ts_Rank(decay_linear(correlation(IndNeutralize(vwap, IndClass.industry), adv81, 17.4193), 19.848), 7.54455) /` | correlation() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#94` | WorldQuant Alpha#94 | `((rank((vwap - ts_min(vwap, 11.5783)))^Ts_Rank(correlation(Ts_Rank(vwap, 19.6462), Ts_Rank(adv60, 4.02992), 18` | Ts_Min() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#95` | WorldQuant Alpha#95 | `(rank((open - ts_min(open, 12.4105))) < Ts_Rank((rank(correlation(sum(((high + low) / 2), 19.1351), sum(adv40,` | Ts_Min() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#96` | WorldQuant Alpha#96 | `(max(Ts_Rank(decay_linear(correlation(rank(vwap), rank(volume), 3.83878), 4.16783), 8.38151), Ts_Rank(decay_li` | correlation() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#98` | WorldQuant Alpha#98 | `(rank(decay_linear(correlation(vwap, sum(adv5, 26.4719), 4.58418), 7.18088)) - rank(decay_linear(Ts_Rank(Ts_Ar` | ts_sum() 窗口非法 | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#99` | WorldQuant Alpha#99 | `((rank(correlation(sum(((high + low) / 2), 19.8975), sum(adv60, 19.8975), 8.8136)) < rank(correlation(low, vol` | ts_sum() 窗口非法 | https://arxiv.org/pdf/1601.00991 |

## 对时间回归缺自变量（22 条）

> 判据与出处：Qlib `qlib/data/ops.py`：`Slope(feature, N)` 是 feature 与时间序号 [1..N] 的回归斜率，`Resi` / `Rsquare` 同理；本库 `ols_slope(y, x, d)` 是双变量回归，签名不同，不能硬套。

| 因子 | 中文名 | 原文公式（截断） | 卡点 | 出处 |
|---|---|---|---|---|
| `HM:国泰君安191 Alpha#021` | 国泰君安191 Alpha#021 | `Slope(Mean($close,6), 6)/$close` | slope() 窗口或参数不匹配：missing a required argu | https://guorn.com/static/upload/file/3/134065454575605.pdf |
| `HM:国泰君安191 Alpha#116` | 国泰君安191 Alpha#116 | `Slope($close, 20)/$close` | slope() 窗口或参数不匹配：missing a required argu | https://guorn.com/static/upload/file/3/134065454575605.pdf |
| `HM:国泰君安191 Alpha#147` | 国泰君安191 Alpha#147 | `Slope(Mean($close,12), 12)/$close` | slope() 窗口或参数不匹配：missing a required argu | https://guorn.com/static/upload/file/3/134065454575605.pdf |
| `HM:国泰君安191 Alpha#149` | 国泰君安191 Alpha#149 | `Slope(Mean($volume,12), 12)/($volume+1e-12)` | slope() 窗口或参数不匹配：missing a required argu | https://guorn.com/static/upload/file/3/134065454575605.pdf |
| `HM:6日价格线性回归斜率（PLRC）` | 6日价格线性回归斜率（PLRC） | `Slope($close, 6)/($close+1e-12)` | slope() 窗口或参数不匹配：missing a required argu | https://www.joinquant.com/help/api/help |
| `HM:12日价格线性回归斜率（PLRC）` | 12日价格线性回归斜率（PLRC） | `Slope($close, 12)/($close+1e-12)` | slope() 窗口或参数不匹配：missing a required argu | https://www.joinquant.com/help/api/help |
| `HM:24日价格线性回归斜率（PLRC）` | 24日价格线性回归斜率（PLRC） | `Slope($close, 24)/($close+1e-12)` | slope() 窗口或参数不匹配：missing a required argu | https://www.joinquant.com/help/api/help |
| `HM:贝塔（Beta）` | 贝塔（Beta） | `Slope($close/Ref($close,1)-1, 120)` | slope() 窗口或参数不匹配：missing a required argu | https://www.joinquant.com/help/api/help |
| `HM:5日价格趋势斜率（BETA）` | 5日价格趋势斜率（BETA） | `Slope($close, 5)/$close` | slope() 窗口或参数不匹配：missing a required argu | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |
| `HM:10日价格趋势斜率（BETA）` | 10日价格趋势斜率（BETA） | `Slope($close, 10)/$close` | slope() 窗口或参数不匹配：missing a required argu | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |
| `HM:30日价格趋势斜率（BETA）` | 30日价格趋势斜率（BETA） | `Slope($close, 30)/$close` | slope() 窗口或参数不匹配：missing a required argu | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |
| `HM:60日价格趋势斜率（BETA）` | 60日价格趋势斜率（BETA） | `Slope($close, 60)/$close` | slope() 窗口或参数不匹配：missing a required argu | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |
| `HM:5日趋势拟合优度（RSQR）` | 5日趋势拟合优度（RSQR） | `Rsquare($close, 5)` | rsquare() 窗口或参数不匹配：missing a required ar | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |
| `HM:10日趋势拟合优度（RSQR）` | 10日趋势拟合优度（RSQR） | `Rsquare($close, 10)` | rsquare() 窗口或参数不匹配：missing a required ar | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |
| `HM:20日趋势拟合优度（RSQR）` | 20日趋势拟合优度（RSQR） | `Rsquare($close, 20)` | rsquare() 窗口或参数不匹配：missing a required ar | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |
| `HM:30日趋势拟合优度（RSQR）` | 30日趋势拟合优度（RSQR） | `Rsquare($close, 30)` | rsquare() 窗口或参数不匹配：missing a required ar | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |
| `HM:60日趋势拟合优度（RSQR）` | 60日趋势拟合优度（RSQR） | `Rsquare($close, 60)` | rsquare() 窗口或参数不匹配：missing a required ar | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |
| `HM:5日趋势回归残差（RESI）` | 5日趋势回归残差（RESI） | `Resi($close, 5)/$close` | resi() 窗口或参数不匹配：missing a required argum | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |
| `HM:10日趋势回归残差（RESI）` | 10日趋势回归残差（RESI） | `Resi($close, 10)/$close` | resi() 窗口或参数不匹配：missing a required argum | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |
| `HM:20日趋势回归残差（RESI）` | 20日趋势回归残差（RESI） | `Resi($close, 20)/$close` | resi() 窗口或参数不匹配：missing a required argum | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |
| `HM:30日趋势回归残差（RESI）` | 30日趋势回归残差（RESI） | `Resi($close, 30)/$close` | resi() 窗口或参数不匹配：missing a required argum | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |
| `HM:60日趋势回归残差（RESI）` | 60日趋势回归残差（RESI） | `Resi($close, 60)/$close` | resi() 窗口或参数不匹配：missing a required argum | https://github.com/microsoft/qlib/blob/main/qlib/contrib/dat |

## 其它（逐条）（1 条）

| 因子 | 中文名 | 原文公式（截断） | 卡点 | 出处 |
|---|---|---|---|---|
| `HM:SUE` | 标准化未预期盈利（SUE） | `(实际单季盈利 − 公告前最近一致预期盈利) / 过去若干期盈利预测误差标准差。` | 窗口写成占位符：ts_std(..., n) 的窗口写成了名字 n | https://hanming-c.github.io/factor-lit/pdf/[7]HouXueZhang-NB |

## 模糊窗口 → 建议取整

| 原文窗口 | 建议取整 | 出现条数 |
|---|---:|---:|
| 16.2289 | 16 | 1 |
| 4.25197 | 4 | 1 |
| 8.19648 | 8 | 1 |
| 2.72412 | 3 | 1 |
| 4.79344 | 5 | 1 |
| 4.92416 | 5 | 1 |
| 9.0615 | 9 | 1 |
| 14.9655 | 15 | 1 |
| 49.6054 | 50 | 1 |
| 5.07914 | 5 | 1 |
| 8.47743 | 8 | 1 |
| 2.61957 | 3 | 1 |
| 20.6966 | 21 | 1 |
| 6.65053 | 7 | 1 |
| 8.01266 | 8 | 1 |
| 8.06882 | 8 | 1 |
| 8.44728 | 8 | 1 |
| 11.4791 | 11 | 1 |
| 15.1365 | 15 | 1 |
| 37.4843 | 37 | 1 |
| 15.3217 | 15 | 1 |
| 20.7127 | 21 | 1 |
| 4.96796 | 5 | 1 |
| 3.92795 | 4 | 1 |
| 5.50322 | 6 | 1 |
| 7.89291 | 8 | 1 |
| 22.4101 | 22 | 1 |
| 9.91009 | 10 | 1 |
| 4.04545 | 4 | 1 |
| 5.11456 | 5 | 1 |
| 5.53756 | 6 | 1 |
| 1.46063 | 1 | 1 |
| 13.4283 | 13 | 1 |
| 14.8717 | 15 | 1 |
| 17.4842 | 17 | 1 |
| 6.92131 | 7 | 1 |
| 1.24383 | 1 | 1 |
| 11.8259 | 12 | 1 |
| 17.1543 | 17 | 1 |
| 19.383 | 19 | 1 |
| 19.569 | 20 | 1 |
| 8.14941 | 8 | 1 |
| 16.1219 | 16 | 1 |
| 17.9282 | 18 | 1 |
| 12.2883 | 12 | 1 |
| 13.557 | 14 | 1 |
| 2.25164 | 2 | 1 |
| 37.2467 | 37 | 1 |
| 8.22237 | 8 | 1 |
| 12.7054 | 13 | 1 |
| 16.6208 | 17 | 1 |
| 3.69741 | 4 | 1 |
| 13.635 | 14 | 1 |
| 6.40374 | 6 | 1 |
| 8.6911 | 9 | 1 |
| 11.4157 | 11 | 1 |
| 3.51013 | 4 | 1 |
| 6.72611 | 7 | 1 |
| 7.23052 | 7 | 1 |
| 2.14593 | 2 | 1 |
| 6.02936 | 6 | 1 |
| 1.06157 | 1 | 1 |
| 13.9333 | 14 | 1 |
| 8.91644 | 9 | 1 |
| 1.29456 | 1 | 1 |
| 17.8256 | 18 | 1 |
| 17.9171 | 18 | 1 |
| 12.0647 | 12 | 1 |
| 15.6948 | 16 | 1 |
| 16.4662 | 16 | 1 |
| 18.0175 | 18 | 1 |
| 3.43976 | 3 | 1 |
| 4.20501 | 4 | 1 |
| 4.4388 | 4 | 1 |
| 10.1519 | 10 | 1 |
| 18.5188 | 19 | 1 |
| 2.95011 | 3 | 1 |
| 3.72469 | 4 | 1 |
| 6.86671 | 7 | 1 |
| 8.93345 | 9 | 1 |
| 12.4413 | 12 | 1 |
| 4.24304 | 4 | 1 |
| 20.0451 | 20 | 1 |
| 3.1614 | 3 | 1 |
| 5.64125 | 6 | 1 |
| 19.7428 | 20 | 1 |
| 5.77492 | 6 | 1 |
| 6.83313 | 7 | 1 |
| 1.23438 | 1 | 1 |
| 14.6644 | 15 | 1 |
| 3.60973 | 4 | 1 |
| 9.18637 | 9 | 1 |
| 10.1595 | 10 | 1 |
| 3.70596 | 4 | 1 |
| 7.11408 | 7 | 1 |
| 9.61331 | 10 | 1 |
| 1.91233 | 2 | 1 |
| 13.4132 | 13 | 1 |
| 14.4535 | 14 | 1 |
| 2.65461 | 3 | 1 |
| 4.89768 | 5 | 1 |
| 10.1466 | 10 | 1 |
| 15.3012 | 15 | 1 |
| 3.48158 | 3 | 1 |
| 3.79744 | 4 | 1 |
| 5.51607 | 6 | 1 |
| 6.94279 | 7 | 1 |
| 3.21856 | 3 | 1 |
| 4.66719 | 5 | 1 |
| 5.38375 | 5 | 1 |
| 16.398 | 16 | 1 |
| 2.6809 | 3 | 1 |
| 3.83219 | 4 | 1 |
| 4.01303 | 4 | 1 |
| 4.8667 | 5 | 1 |
| 9.74928 | 10 | 1 |
| 14.7221 | 15 | 1 |
| 18.8683 | 19 | 1 |
| 6.80584 | 7 | 1 |
| 6.94024 | 7 | 1 |
| 7.58555 | 8 | 1 |
| 16.2664 | 16 | 1 |
| 17.4193 | 17 | 1 |
| 19.848 | 20 | 1 |
| 2.77377 | 3 | 1 |
| 7.54455 | 8 | 1 |
| 11.5783 | 12 | 1 |
| 18.0926 | 18 | 1 |
| 19.6462 | 20 | 1 |
| 2.70756 | 3 | 1 |
| 4.02992 | 4 | 1 |
| 11.7584 | 12 | 1 |
| 12.4105 | 12 | 1 |
| 12.8742 | 13 | 1 |
| 19.1351 | 19 | 1 |
| 12.6556 | 13 | 1 |
| 13.4143 | 13 | 1 |
| 14.0365 | 14 | 1 |
| 3.65459 | 4 | 1 |
| 3.83878 | 4 | 1 |
| 4.13242 | 4 | 1 |
| 4.16783 | 4 | 1 |
| 7.45404 | 7 | 1 |
| 8.38151 | 8 | 1 |
| 20.8187 | 21 | 1 |
| 26.4719 | 26 | 1 |
| 4.58418 | 5 | 1 |
| 6.95668 | 7 | 1 |
| 7.18088 | 7 | 1 |
| 8.07206 | 8 | 1 |
| 8.62571 | 9 | 1 |
| 19.8975 | 20 | 1 |
| 6.28259 | 6 | 1 |
| 8.8136 | 9 | 1 |
