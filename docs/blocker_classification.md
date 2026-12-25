# 因子编译卡点分类（自动生成）

字典：`/Users/hanmingcui/Desktop/quant_research/site/factor-db/data/dictionary.csv`，共 1141 条；拿到机器表达式 1113 条（其中 1051 条来自公式列转写）。

| 分类 | 条数 | 处置 |
|---|---:|---|
| 已编译 | 961 | 可直接生成提交目录 |
| 已编译（demo 面板缺列） | 82 | 表达式可用；提交时由对方补列 |
| 非公式：方法描述 | 28 | 原文是自然语言/建模流程，等研究侧给写法或落成字段 |
| 写法待修 | 23 | 转录截断或用了不支持的结构，需回原文补全 |
| 缺算子（模型类为主） | 18 | 模型类离线落成字段；其余按清单确认 |
| 缺字段 | 17 | 要么接入数据，要么在字典里改用已有字段（逐条建议见清单） |
| 测试参考值生成失败 | 10 | 表达式能读；合成测试没出有效点或含无穷，属工程待修 |
| 模型/记法待显式化 | 1 | 需要研究侧给出显式写法 |
| 窗口/参数待确认 | 1 | 需拍板取整与映射规则（见窗口清单） |

## 写法待修（23 条）

| 因子 | 中文名 | 原文公式（截断） | 卡点 |
|---|---|---|---|
| `HM:固定日历增强成长因子 Growth_Cal_LHN` | 固定日历增强成长因子 Growth_Cal_LHN | `在原始成长因子 Growth（累计归母净利润同比增速+利润水位）基础上，按月调整基数暴露：2、9、11月偏向低基数组，1、6月偏向高基数组，其余月份保持中性` | E_SYNTAX: invalid syntax |
| `HM:ETF流量价格冲击反转因子 EFPI10` | ETF流量价格冲击反转因子 EFPI10 | `EFPI10 = ERFS10 × Amihud × (1/ln(MktCap))，其中 ERFS10 为过去 10 日 ETF 净申赎穿透至个股的相对流量冲击` | E_SYNTAX: invalid syntax |
| `HM:WorldQuant Alpha#97` | WorldQuant Alpha#97 | `((rank(decay_linear(delta(IndNeutralize(((low * 0.721001) + (vwap * (1 - 0.72100` | E_SYNTAX: invalid syntax |
| `HM:WorldQuant Alpha#73` | WorldQuant Alpha#73 | `(max(rank(decay_linear(delta(vwap, 4.72775), 2.91864)), Ts_Rank(decay_linear(((d` | E_SYNTAX: invalid syntax |
| `HM:ViT 视觉模型 K线因子` | ViT 视觉模型 K线因子 | `将 K 线图作为图像输入视觉 Transformer（ViT），以模型输出构建选股因子（作为 Kronos 的对照基线）` | E_SYNTAX: invalid syntax. Perhaps you forgot a comma? |
| `HM:盈利-现金流-应计分解因子（A股）` | 盈利-现金流-应计分解因子（A股） | `把净利润 E 分解为经营现金流 OCF、应计 Accruals 与非经常性损益 NRGLs，分别以 Fama-MacBeth 回归预测次年股票收益（控制 log` | E_SYNTAX: invalid syntax |
| `HM:个股收益共振因子 PC1` | 个股收益共振因子 PC1 | `基于收益加权二阶矩矩阵 M = Σ(r_t × r_t^T × /r_m,t/) 提取第一主成分载荷，衡量主要共同收益模式对个股收益变化的解释占比；r_t 为截` | E_SYNTAX: invalid syntax |
| `HM:行业盈利质量因子 ROE_TTM 环比增量` | 行业盈利质量因子 ROE_TTM 环比增量 | `净资产收益率（TTM）环比增量，行业层面市值加权（原文因子代码 roe_ttm_qoq），行业层面聚合后做截面排序` | E_SYNTAX: invalid syntax |
| `HM:行业成长因子 归母净利润累计值同比增长率增速` | 行业成长因子 归母净利润累计值同比增长率增速 | `归母净利润（累计值）同比增长率的增速（原文因子代码 np_belongto_parcomsh_yoygr_qoq），行业层面聚合后做截面排序` | E_SYNTAX: invalid syntax |
| `HM:WorldQuant Alpha#60` | WorldQuant Alpha#60 | `(0 - (1 * ((2 * scale(rank(((((close - low) - (high - close)) / (high - low)) * ` | E_SYNTAX: invalid syntax |
| `HM:WorldQuant Alpha#86` | WorldQuant Alpha#86 | `((Ts_Rank(correlation(close, sum(adv20, 14.7444), 6.00049), 20.4195) < rank(((op` | E_SYNTAX: invalid syntax |
| `HM:国泰君安191 Alpha#069` | 国泰君安191 Alpha#069 | `If(Sum(If($open<=Ref($open,1),0,Greater($high-$open,$open-Ref($open,1))),20)>Sum` | E_SYNTAX: expression cannot contain assignment, perhaps you  |
| `HM:国泰君安191 Alpha#157` | 国泰君安191 Alpha#157 | `Less(Rank(Rank(Log(Sum(Min(Rank(Rank(-1*Rank(Delta($close-$open,5),1)),1),1),2),` | E_SYNTAX: unmatched ')' |
| `HM:非线性规模因子（NLIZE）` | 非线性规模因子（NLIZE） | `residualize(size^3, [size])` | E_SYNTAX: 不支持的语法节点 List |
| `HM:动量·60 月回归截距（HAlpha）（HAlpha）` | 动量·60 月回归截距（HAlpha）（HAlpha） | `HAlpha = alpha(close, 上证综指, 60M)（60 个月滚动回归截距）` | E_SYNTAX: invalid syntax. Perhaps you forgot a comma? |
| `HM:1 月动量（return_1m）` | 1 月动量（return_1m） | `return(close, 1M)` | E_SYNTAX: invalid syntax |
| `HM:3 月动量（return_3m）` | 3 月动量（return_3m） | `return(close, 3M)` | E_SYNTAX: invalid syntax |
| `HM:6 月动量（return_6m）` | 6 月动量（return_6m） | `return(close, 6M)` | E_SYNTAX: invalid syntax |
| `HM:12 月动量（return_12m）` | 12 月动量（return_12m） | `return(close, 12M)` | E_SYNTAX: invalid syntax |
| `HM:1 月指数衰减换手加权动量（exp_wgt_return_1m）` | 1 月指数衰减换手加权动量（exp_wgt_return_1m） | `sum(ret_d * turn_d * exp(-x_d/1M/4), 1M) / sum(turn_d * exp(-x_d/1M/4), 1M)` | E_SYNTAX: invalid decimal literal |
| `HM:3 月指数衰减换手加权动量（exp_wgt_return_3m）` | 3 月指数衰减换手加权动量（exp_wgt_return_3m） | `sum(ret_d * turn_d * exp(-x_d/3M/4), 3M) / sum(turn_d * exp(-x_d/3M/4), 3M)` | E_SYNTAX: invalid decimal literal |
| `HM:6 月指数衰减换手加权动量（exp_wgt_return_6m）` | 6 月指数衰减换手加权动量（exp_wgt_return_6m） | `sum(ret_d * turn_d * exp(-x_d/6M/4), 6M) / sum(turn_d * exp(-x_d/6M/4), 6M)` | E_SYNTAX: invalid decimal literal |
| `HM:12 月指数衰减换手加权动量（exp_wgt_return_12m）` | 12 月指数衰减换手加权动量（exp_wgt_return_12m） | `sum(ret_d * turn_d * exp(-x_d/12M/4), 12M) / sum(turn_d * exp(-x_d/12M/4), 12M)` | E_SYNTAX: invalid decimal literal |

## 非公式：方法描述（28 条）

| 因子 | 中文名 | 原文公式（截断） | 卡点 |
|---|---|---|---|
| `HM:交易行为合成因子（开源金工）` | 交易行为合成因子（开源金工） | `交易行为类因子在行业内去极值+标准化后，按过去 12 期因子 ICIR 滚动加权合成` | 原文是方法描述，不是可执行公式：交易行为类因子在行业内去极值+标准化后，按过去 12 期因子 ICIR 滚动加权合成（需 |
| `HM:可解释ML因子（XGBoost+SHAP 分解，A股）` | 可解释ML因子（XGBoost+SHAP 分解，A股） | `55 个公司特征输入 XGBoost，60 个月滚动窗口训练；用 TreeSHAP 把预测分解为可审计的因子贡献（行为/估值等）` | 原文是方法描述，不是可执行公式：55 个公司特征输入 XGBoost，60 个月滚动窗口训练；用 TreeSHAP 把预 |
| `HM:Kronos 时序模型直接预测因子` | Kronos 时序模型直接预测因子 | `金融垂直领域时序大模型 Kronos 对个股未来收益做时序预测，取预测值作截面选股因子（原文：直接从时间序列预测观察）` | 原文是方法描述，不是可执行公式：金融垂直领域时序大模型 Kronos 对个股未来收益做时序预测，取预测值作截面选股因子（ |
| `HM:Kronos 向量回归因子` | Kronos 向量回归因子 | `用 Kronos 模型隐向量做回归（vector regression）预测未来收益，取拟合值作截面因子` | 原文是方法描述，不是可执行公式：用 Kronos 模型隐向量做回归（vector regression）预测未来收益，取 |
| `HM:行业12个月动量因子` | 行业12个月动量因子 | `行业过去 12 个月收益（中信一级行业层面横截面排序）` | 原文是方法描述，不是可执行公式：行业过去 12 个月收益（中信一级行业层面横截面排序）（需要研究侧给出写法或落成字段） |
| `HM:行业ROE同比改善因子` | 行业ROE同比改善因子 | `行业整体 ROE 的同比改善幅度（中信一级行业层面）` | 原文是方法描述，不是可执行公式：行业整体 ROE 的同比改善幅度（中信一级行业层面）（需要研究侧给出写法或落成字段） |
| `HM:行业分析师预期3个月修正因子` | 行业分析师预期3个月修正因子 | `分析师一致预期（EPS/净利润）的 3 个月修正幅度，行业层面聚合（中信一级行业）` | 原文是方法描述，不是可执行公式：分析师一致预期（EPS/净利润）的 3 个月修正幅度，行业层面聚合（中信一级行业）（需要 |
| `HM:Amihud 非流动性因子（A股十分组）` | Amihud 非流动性因子（A股十分组） | `Amihud illiquidity＝/日收益/ / 日成交额，月度取均值后截面排序，构建十分组组合` | 原文是方法描述，不是可执行公式：Amihud illiquidity＝/日收益/ / 日成交额，月度取均值后截面排序，构 |
| `HM:换手率流动性因子（A股十分组）` | 换手率流动性因子（A股十分组） | `月度换手率截面排序构建十分组组合（与 Amihud 并列的简单流动性代理）` | 原文是方法描述，不是可执行公式：月度换手率截面排序构建十分组组合（与 Amihud 并列的简单流动性代理）（需要研究侧给 |
| `HM:流动性复合得分因子` | 流动性复合得分因子 | `Amihud 与换手率等流动性指标的标准化复合得分，截面十分组` | 原文是方法描述，不是可执行公式：Amihud 与换手率等流动性指标的标准化复合得分，截面十分组（需要研究侧给出写法或落成 |
| `HM:投资者因子 SophMinusOther（机构持仓）` | 投资者因子 SophMinusOther（机构持仓） | `对 10 类机构持仓做 PCA，取「成熟机构 − 其他机构」的持仓组合构建可交易收益差（Betermier et al. 2025 方法）` | 原文是方法描述，不是可执行公式：对 10 类机构持仓做 PCA，取「成熟机构 − 其他机构」的持仓组合构建可交易收益差（ |
| `HM:Auto-Alpha 自动因子库（框架型）` | Auto-Alpha 自动因子库（框架型） | `从 120 篇研报出发自动构建初始因子库（32 个），演进到 105 个因子的快照；因子＝给定信息下对股票预期相对收益打分` | 原文是方法描述，不是可执行公式：从 120 篇研报出发自动构建初始因子库（32 个），演进到 105 个因子的快照；因子 |
| `HM:AlphaRLM 文献驱动符号因子` | AlphaRLM 文献驱动符号因子 | `以文献为条件约束 LLM 生成符号化因子表达式，经 XGBoost 特征重要性筛选后进入收益预测与组合回测（剔除 A 股涨跌停股、扣交易成本）` | 原文是方法描述，不是可执行公式：以文献为条件约束 LLM 生成符号化因子表达式，经 XGBoost 特征重要性筛选后进入 |
| `HM:60特征 ML 随机折扣因子（SDF）` | 60特征 ML 随机折扣因子（SDF） | `用 60 个公司特征构建随机折扣因子（含对抗神经网络、收缩估计等 12 种 ML 口径），比较四因子模型与中国 A 股样本外表现` | 原文是方法描述，不是可执行公式：用 60 个公司特征构建随机折扣因子（含对抗神经网络、收缩估计等 12 种 ML 口径） |
| `HM:非经常性损益 NRGLs 因子` | 非经常性损益 NRGLs 因子 | `非经常性损益（non-recurring gains and losses）/ 总资产，作为盈余质量的拆分项，横截面预测后续年度收益` | 原文是方法描述，不是可执行公式：非经常性损益（non-recurring gains and losses）/ 总资产， |
| `HM:SVR 多周期趋势因子（A股）` | SVR 多周期趋势因子（A股） | `以短、中、长三类移动平均训练支持向量回归（SVR），构造多周期趋势信号，按信号分组做多空组合` | 原文是方法描述，不是可执行公式：以短、中、长三类移动平均训练支持向量回归（SVR），构造多周期趋势信号，按信号分组做多空 |
| `HM:成长板 ML 收益预测因子` | 成长板 ML 收益预测因子 | `对科创板/创业板 A 股（含 ST）构造机器学习收益预测因子，按预测值分组做多空（月度调仓、等权）` | 原文是方法描述，不是可执行公式：对科创板/创业板 A 股（含 ST）构造机器学习收益预测因子，按预测值分组做多空（月度调 |
| `HM:成长板特质波动率因子` | 成长板特质波动率因子 | `以 FF-3 残差定义特质波动率，在科创/创业板样本内按残差波动率分组做多空` | 原文是方法描述，不是可执行公式：以 FF-3 残差定义特质波动率，在科创/创业板样本内按残差波动率分组做多空（需要研究侧 |
| `HM:异常分析师覆盖度因子（A股）` | 异常分析师覆盖度因子（A股） | `异常分析师覆盖度＝实际覆盖数量相对预期的偏离（区分明星分析师与否），横截面预测未来股票收益` | 原文是方法描述，不是可执行公式：异常分析师覆盖度＝实际覆盖数量相对预期的偏离（区分明星分析师与否），横截面预测未来股票收 |
| `HM:显著性变化因子（A股）` | 显著性变化因子（A股） | `个股「显著性（salience）的变化」：以价格与成交的相对突出程度变化构造横截面因子` | 原文是方法描述，不是可执行公式：个股「显著性（salience）的变化」：以价格与成交的相对突出程度变化构造横截面因子（ |
| `HM:滚动日历增强成长因子 Growth_Cal_Roll` | 滚动日历增强成长因子 Growth_Cal_Roll | `每年年初根据过去六年同月表现确定各月高/低基数倾斜方向，动态调整成长因子的基数暴露` | 原文是方法描述，不是可执行公式：每年年初根据过去六年同月表现确定各月高/低基数倾斜方向，动态调整成长因子的基数暴露（需要 |
| `HM:股票关联中心性因子 Katz` | 股票关联中心性因子 Katz | `以股票间收益率相关系数构造相似距离 d_ij = √(2(1-ρ_ij))，通过 Kruskal 最小生成树保留全市场连通骨架，再计算 Katz 中心性 c =` | 原文是方法描述，不是可执行公式：以股票间收益率相关系数构造相似距离 d_ij = √(2(1-ρ_ij))，通过 Kru |
| `HM:行业盈利质量因子 单季度ROA 同比增量` | 行业盈利质量因子 单季度ROA 同比增量 | `单季度总资产净利率（ROA）同比增量（原文因子代码 qfa_roa_yoy），行业层面聚合后做截面排序` | 原文是方法描述，不是可执行公式：单季度总资产净利率（ROA）同比增量（原文因子代码 qfa_roa_yoy），行业层面聚 |
| `HM:行业盈利质量因子 销售净利率 TTM 环比增量` | 行业盈利质量因子 销售净利率 TTM 环比增量 | `销售净利率（TTM）环比增量（原文因子代码 netprofitmargin_ttm_qoq），行业层面聚合后做截面排序` | 原文是方法描述，不是可执行公式：销售净利率（TTM）环比增量（原文因子代码 netprofitmargin_ttm_qo |
| `HM:行业盈利质量因子 销售毛利率累计值同比增量` | 行业盈利质量因子 销售毛利率累计值同比增量 | `销售毛利率（累计值）同比增量（原文因子代码 grossprofitmargin_yoy），行业层面聚合后做截面排序` | 原文是方法描述，不是可执行公式：销售毛利率（累计值）同比增量（原文因子代码 grossprofitmargin_yoy） |
| `HM:行业成长因子 营业收入 TTM 同比增长率增速` | 行业成长因子 营业收入 TTM 同比增长率增速 | `营业收入（TTM）同比增长率的增速（二阶变化）（原文因子代码 or_ttm2_yoygr_qoq），行业层面聚合后做截面排序` | 原文是方法描述，不是可执行公式：营业收入（TTM）同比增长率的增速（二阶变化）（原文因子代码 or_ttm2_yoygr |
| `HM:行业财务杠杆因子 资产负债率同比增量` | 行业财务杠杆因子 资产负债率同比增量 | `资产负债率同比增量（负向，取反后使用）（原文因子代码 debttoassets_yoy），行业层面聚合后做截面排序` | 原文是方法描述，不是可执行公式：资产负债率同比增量（负向，取反后使用）（原文因子代码 debttoassets_yoy） |
| `HM:行业营运效率因子 总资产周转率同比增量` | 行业营运效率因子 总资产周转率同比增量 | `总资产周转率同比增量（原文因子代码 assetsturn_yoy），行业层面聚合后做截面排序` | 原文是方法描述，不是可执行公式：总资产周转率同比增量（原文因子代码 assetsturn_yoy），行业层面聚合后做截面 |

## 测试参考值生成失败（10 条）

| 因子 | 中文名 | 原文公式（截断） | 卡点 |
|---|---|---|---|
| `HM:WorldQuant Alpha#15` | WorldQuant Alpha#15 | `-1 * sum(rank(correlation(rank(HIGH), rank(VOLUME), 3)), 3)` | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 |
| `HM:WorldQuant Alpha#71` | WorldQuant Alpha#71 | `max(Ts_Rank(decay_linear(correlation(Ts_Rank(close, 3.43976), Ts_Rank(adv180, 12` | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 |
| `HM:WorldQuant Alpha#96` | WorldQuant Alpha#96 | `(max(Ts_Rank(decay_linear(correlation(rank(vwap), rank(volume), 3.83878), 4.1678` | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 |
| `HM:26日容量比率（VR）` | 26日容量比率（VR） | `VR($close, $volume, 26)` | 未能生成测试参考值：测试结果含无穷值 |
| `HM:12日容量比率（VR）` | 12日容量比率（VR） | `VR($close, $volume, 12)` | 未能生成测试参考值：测试结果含无穷值 |
| `HM:26日意愿指标（BR）` | 26日意愿指标（BR） | `BR($open, $close, $high, $low, 26)` | 未能生成测试参考值：测试结果含无穷值 |
| `HM:14日资金流量指标（MFI）` | 14日资金流量指标（MFI） | `MFI($close, $high, $low, $volume, 14)` | 未能生成测试参考值：测试结果含无穷值 |
| `HM:9日资金流量指标（MFI）` | 9日资金流量指标（MFI） | `MFI($close, $high, $low, $volume, 9)` | 未能生成测试参考值：测试结果含无穷值 |
| `HM:意愿指标（BR）` | 意愿指标（BR） | `BR($open, $close, $high, $low, 20)` | 未能生成测试参考值：测试结果含无穷值 |
| `HM:容量比率（VR）` | 容量比率（VR） | `VR($close, $volume, 20)` | 未能生成测试参考值：测试结果含无穷值 |

## 缺字段（17 条）

| 因子 | 中文名 | 原文公式（截断） | 卡点 |
|---|---|---|---|
| `HM:WorldQuant Alpha#58` | WorldQuant Alpha#58 | `(-1 * Ts_Rank(decay_linear(correlation(IndNeutralize(vwap, IndClass.sector), vol` | 未登记字段：sector |
| `HM:WorldQuant Alpha#82` | WorldQuant Alpha#82 | `(min(rank(decay_linear(delta(open, 1.46063), 14.8717)), Ts_Rank(decay_linear(cor` | 未登记字段：sector |
| `HM:WorldQuant Alpha#76` | WorldQuant Alpha#76 | `(max(rank(decay_linear(delta(vwap, 1.24383), 11.8259)), Ts_Rank(decay_linear(Ts_` | 未登记字段：sector |
| `HM:WorldQuant Alpha#48` | WorldQuant Alpha#48 | `(indneutralize(((correlation(delta(close, 1), delta(delay(close, 1), 1), 250) * ` | 未登记字段：subindustry |
| `HM:WorldQuant Alpha#67` | WorldQuant Alpha#67 | `((rank((high - ts_min(high, 2.14593)))^rank(correlation(IndNeutralize(vwap, IndC` | 未登记字段：sector, subindustry |
| `HM:WorldQuant Alpha#79` | WorldQuant Alpha#79 | `(rank(delta(IndNeutralize(((close * 0.60733) + (open * (1 - 0.60733))), IndClass` | 未登记字段：sector |
| `HM:WorldQuant Alpha#90` | WorldQuant Alpha#90 | `((rank((close - ts_max(close, 4.66719)))^Ts_Rank(correlation(IndNeutralize(adv40` | 未登记字段：subindustry |
| `HM:WorldQuant Alpha#100` | WorldQuant Alpha#100 | `(0 - (1 * (((1.5 * scale(indneutralize(indneutralize(rank(((((close - low) - (hi` | 未登记字段：subindustry |
| `HM:规模因子（SIZE）` | 规模因子（SIZE） | `ln(close * total_shares)` | 未登记字段：total_shares |
| `HM:流动性因子（LIQUIDITY）` | 流动性因子（LIQUIDITY） | `w1*log(avg_turnover_21d) + w2*log(avg_turnover_60d) + w3*log(avg_turnover_252d)` | 未登记字段：w1, w2, w3 |
| `HM:特质残差波动率因子（RESVOL）` | 特质残差波动率因子（RESVOL） | `std(residual_return, 60) where residual from style/industry regression` | 未登记字段：residual_return |
| `HM:Alpha6（量价·遗传规划）` | Alpha6（量价·遗传规划） | `-ts_cov(ts_max(turn, 7), free_turn, 9)` | 未登记字段：free_turn |
| `HM:Alpha9（量价·遗传规划）` | Alpha9（量价·遗传规划） | `-mul(free_turn, mul(ts_cov(low, high, 5), delta(low, 5)))` | 未登记字段：free_turn |
| `HM:Alpha11（量价·遗传规划）` | Alpha11（量价·遗传规划） | `-ts_cov(mul(close, return1), turn, 7)` | 未登记字段：return1 |
| `HM:Alpha12（量价·遗传规划）` | Alpha12（量价·遗传规划） | `-ts_cov(mul(close, return1), turn, 4)` | 未登记字段：return1 |
| `HM:Alpha15（量价·遗传规划）` | Alpha15（量价·遗传规划） | `-mul(free_turn, mul(high, delta(low, 5)))` | 未登记字段：free_turn |
| `HM:Alpha16（量价·遗传规划）` | Alpha16（量价·遗传规划） | `-mul(return1, mul(turn, decay_linear(turn, 5)))` | 未登记字段：return1 |

## 缺算子（模型类为主）（18 条）

| 因子 | 中文名 | 原文公式（截断） | 卡点 |
|---|---|---|---|
| `HM:深度学习全频段融合因子` | 深度学习全频段融合因子 | `GRU/GAN/Transformer 对高频+低频量价端到端挖掘，月度/周度输出信号` | 未登记算子：dl_predict |
| `HM:Score_v5 深度学习因子` | Score_v5 深度学习因子 | `未见公开公式（深度学习打分模型）` | 未登记算子：dl_predict |
| `HM:GAN_GRU 因子` | GAN_GRU 因子 | `GAN+GRU 合成选股因子` | 未登记算子：dl_predict |
| `HM:VolSDEFactor 符号波动率因子` | VolSDEFactor 符号波动率因子 | `符号回归生成公式 + 随机波动率(OU)参数化` | 未登记算子：sde_vol, symbolic_regression |
| `HM:宏观新闻跳跃风险因子` | 宏观新闻跳跃风险因子 | `高频跳跃事件 + LLM新闻分类 → 年度再平衡 Fama-MacBeth 因子组合` | 未登记算子：fama_macbeth |
| `HM:预期特质波动率 Expected IVOL` | 预期特质波动率 Expected IVOL | `已实现IVOL分解为样本外预测分量(expected)+暂时分量` | 未登记算子：expected_component |
| `HM:债券信号股票因子` | 债券信号股票因子 | `26个债券特征排序组合的共同变动 → 映射至发行人股票` | 未登记算子：map_to_equity, pca |
| `HM:行业低自由流通换手因子` | 行业低自由流通换手因子 | `行业成分股按自由流通市值加权的换手率（取低值方向，中信一级行业层面）` | 未登记算子：行业成分股按自由cap加权的turn |
| `HM:20日资金流（Money Flow）` | 20日资金流（Money Flow） | `MoneyFlow($close, $volume, $vwap, 20)` | 未登记算子：MoneyFlow |
| `HM:特异度 IVR_1M（单因子拟合度）` | 特异度 IVR_1M（单因子拟合度） | `1 - rsq(close, market_return, 20)  # 过去20日对市场收益回归的拟合度取补（原文：1-过去20日Fama-French三因子` | 未登记算子：rsq |
| `HM:Alpha7（量价·遗传规划）` | Alpha7（量价·遗传规划） | `rank_div(rank_sub(rank_div(close, open), open), ts_min(sub(free_turn, close), 3)` | 未登记算子：rank_div, rank_sub |
| `HM:Alpha10（量价·遗传规划）` | Alpha10（量价·遗传规划） | `-div(add(turn, volume), ts_zscore(close, 9))` | 未登记算子：ts_zscore |
| `HM:Alpha13（量价·遗传规划）` | Alpha13（量价·遗传规划） | `-div(rank_div(vwap, volume), ts_prod(close, 10))` | 未登记算子：rank_div |
| `HM:Alpha17（量价·遗传规划）` | Alpha17（量价·遗传规划） | `ts_cov(mul(close, rank_div(close, return1)), high, 10)` | 未登记算子：rank_div |
| `HM:Alpha20（量价·遗传规划）` | Alpha20（量价·遗传规划） | `mul(free_turn, rank_sub(open, delta(volume, 9)))` | 未登记算子：rank_sub |
| `HM:Alpha22（量价·遗传规划）` | Alpha22（量价·遗传规划） | `rank_div(open, volume)` | 未登记算子：rank_div |
| `HM:Alpha23（量价·遗传规划）` | Alpha23（量价·遗传规划） | `-sigmoid(rank_div(mul(volume, high), rank(high)))` | 未登记算子：rank_div |
| `HM:Alpha24（量价·遗传规划）` | Alpha24（量价·遗传规划） | `sigmoid(ts_prod(rank_div(vwap, free_turn), 3))` | 未登记算子：rank_div |

## 模型/记法待显式化（1 条）

| 因子 | 中文名 | 原文公式（截断） | 卡点 |
|---|---|---|---|
| `HM:结构化情绪因子（特征解释 vs 残差）` | 结构化情绪因子（特征解释 vs 残差） | `415个公司特征分解注意力/情绪为 explained + residual 两部分` | 回归记法待显式化：请列出被解释变量与各解释变量字段（单变量用 ols_resid/Resi(y, x, d)，多变量用  |

## 窗口/参数待确认（1 条）

| 因子 | 中文名 | 原文公式（截断） | 卡点 |
|---|---|---|---|
| `HM:SUE` | 标准化未预期盈利（SUE） | `(实际单季盈利 − 公告前最近一致预期盈利) / 过去若干期盈利预测误差标准差。` | 窗口写成占位符：ts_std(..., n) 的窗口写成了名字 n（回原文定窗口，不猜） |
