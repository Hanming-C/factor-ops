# 因子库算子需求盘点（自动生成）

字典：`/Users/hanmingcui/Desktop/quant_research/site/factor-db/data/dictionary.csv`　记录 1125 条，有机器表达式 62 条（解析通过 57、被拒 5）。

公式里出现的不同函数名 144 个，算子库已覆盖 77 个，缺 67 个。

已覆盖只代表「本库能按这个名字求值」，不代表该因子已通过验证。

## 缺口按解决办法归类

| 类别 | 名字数 | 涉及因子数 |
|---|---:|---:|
| 字段或写法（应改写为字段 / ts_xxx(x, n)） | 6 | 12 |
| 模型类（算子库不承担） | 10 | 9 |
| 技术指标名（用基础算子展开，不必新增算子） | 51 | 99 |

技术指标名不是算子：在 `src/ashare_ops/indicators.json` 里用已登记算子写成表达式，再由 `tools/indicator_expand.py` 生成 `docs/indicators.md`（含展开式与实跑状态）。

### 字段或写法（应改写为字段 / ts_xxx(x, n)）

`Amount`（3）、`SharpeRatio`（3）、`mean20`（3）、`PE`（1）、`net_profit_yoy`（1）、`std60`（1）

### 模型类（算子库不承担）

`dl_predict`（3）、`llm_tag`（2）、`expected_component`（1）、`fama_macbeth`（1）、`jump_features`（1）、`map_to_equity`（1）、`pca`（1）、`predict`（1）、`sde_vol`（1）、`symbolic_regression`（1）

### 技术指标名（用基础算子展开，不必新增算子）

`ATR`（7）、`CCI`（5）、`BOLL_DN`（4）、`BOLL_UP`（4）、`RSI`（4）、`TRIX`（4）、`VPT`（4）、`AR`（3）、`BIAS`（3）、`BOLL_MID`（3）、`BR`（3）、`VR`（3）、`ADX`（2）、`ADXR`（2）、`BBI`（2）、`CR`（2）、`MDI`（2）、`MFI`（2）、`PDI`（2）、`PSY`（2）、`PSYMA`（2）、`STD_TDX`（2）、`TAQ_DN`（2）、`TAQ_MID`（2）、`TAQ_UP`（2）、`TRMA`（2）、`WR`（2）、`WVAD`（2）、`AroonDown`（1）、`AroonUp`（1）、`BearPower`（1）、`BullPower`（1）、`CumulativeRange`（1）、`DFMA_DIF`（1）、`DFMA_DIFMA`（1）、`DPO`（1）、`EMV`（1）、`KTN_DN`（1）、`KTN_MID`（1）、`KTN_UP`（1）、`MADPO`（1）、`MAEMV`（1）、`MAROC`（1）、`MASS`（1）、`MA_MASS`（1）、`MTM`（1）、`MTMMA`（1）、`MoneyFlow`（1）、`OBV`（1）、`ROC`（1）、`VOSC`（1）

## 已覆盖的名字

`Abs`、`Corr`、`Cov`、`CsRank`、`Delta`、`EMA`、`Greater`、`IdxMax`、`IdxMin`、`If`、`IndNeutralize`、`Kurtosis`、`Less`、`Log`、`Max`、`Mean`、`Min`、`Power`、`PriceRank`、`Quantile`、`Rank`、`Ref`、`Resi`、`Rsquare`、`SMA`、`Sign`、`SignedPower`、`Skewness`、`Slope`、`Std`、`Sum`、`TsArgmax`、`TsArgmin`、`Ts_ArgMax`、`Ts_ArgMin`、`Ts_Rank`、`Variance`、`WMA`、`abs`、`avg`、`correlation`、`count`、`covariance`、`decay_linear`、`delay`、`delta`、`indneutralize`、`industry_mean`、`industry_median`、`ln`、`log`、`max`、`mean`、`min`、`ols_resid`、`ols_slope`、`product`、`rank`、`resid`、`residualize`、`rolling_ols_beta`、`scale`、`sign`、`sqrt`、`std`、`stddev`、`sum`、`ts_argmax`、`ts_argmin`、`ts_max`、`ts_mean`、`ts_median`、`ts_min`、`ts_rank`、`ts_std`、`ts_sum`、`zscore`
