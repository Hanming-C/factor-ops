# 算子缺口处置清单

上游 commit：`64c063a7479c`（基线上游 + 我们的算子补丁，补丁指纹 `5500cb475dc2d1f6`）

## 一、必须补进算子库（补丁也没盖住）

无。

## 二、补丁已实现、等上游合入（不算搁置）

- `GROUP_MEAN`：2 条因子 （HM:INDUSTRY_MOM_12_1、HM:产能周期文本因子）
- `MAX2`：2 条因子 （HM:SHADOW_RATIO_20、HM:TURNOVER_VOL_60）
- `MULTIRESID`：1 条因子 （HM:IVOL_60）
- `REGRESID`：1 条因子 （HM:IVOL_60_MKT）
- `TS_MEDIAN`：1 条因子 （HM:TARGET_RETURN）
- `VECMEDIAN25`：1 条因子 （HM:同行相对现金盈利 PR-CP）
- `VECTOR_STD`：1 条因子 （HM:EST_DISPERSION）
- `ZSCORE`：1 条因子 （HM:研报文本复合因子）

## 三、需要研究侧给口径（不是算子问题）

- `HM:深度学习全频段融合因子`（BLOCKED_MODEL）：dl_predict 属于模型/映射类实现，不是算子库能补的：需要先确定模型与输入口径
- `HM:Score_v5 深度学习因子`（BLOCKED_MODEL）：dl_predict 属于模型/映射类实现，不是算子库能补的：需要先确定模型与输入口径
- `HM:GAN_GRU 因子`（BLOCKED_MODEL）：dl_predict 属于模型/映射类实现，不是算子库能补的：需要先确定模型与输入口径
- `HM:结构化情绪因子（特征解释 vs 残差）`（BLOCKED_SYNTAX）：E_SYNTAX: invalid syntax. Perhaps you forgot a comma?
- `HM:VolSDEFactor 符号波动率因子`（BLOCKED_MODEL）：sde_vol 属于模型/映射类实现，不是算子库能补的：需要先确定模型与输入口径
- `HM:宏观新闻跳跃风险因子`（BLOCKED_MODEL）：fama_macbeth 属于模型/映射类实现，不是算子库能补的：需要先确定模型与输入口径
- `HM:预期特质波动率 Expected IVOL`（BLOCKED_MODEL）：expected_component 属于模型/映射类实现，不是算子库能补的：需要先确定模型与输入口径
- `HM:债券信号股票因子`（BLOCKED_MODEL）：map_to_equity 属于模型/映射类实现，不是算子库能补的：需要先确定模型与输入口径
- `HM:SUE`（BLOCKED_WINDOW）：窗口/次幂参数未绑定到具体数值：n
