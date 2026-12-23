# 剩余卡点清单：字段 / 写法 / 算子（自动生成）

字典：`/Users/hanmingcui/Desktop/quant_research/site/factor-db/data/dictionary.csv`，共 1125 条。

窗口/参数那一类在 `docs/window_backlog.md`；本清单是其余三类。分组与建议都是机械判据（按编译器状态与字段名/算子名对照），**需要研究侧给口径的条目已逐条标出**。

| 分组 | 条数 |
|---|---:|
| 非公式：方法描述（等研究侧给写法） | 28 |
| 测试参考值生成失败（工程待修） | 22 |
| 写法待修（转录截断或结构不支持） | 14 |
| 缺字段 / 字段名不认 | 13 |
| 缺算子（多为模型类） | 9 |

## 非公式：方法描述（等研究侧给写法）（28 条）

| 因子 | 中文名 | 卡点 | 建议处置 | 原文公式（截断） | 出处 |
|---|---|---|---|---|---|
| `HM:交易行为合成因子（开源金工）` | 交易行为合成因子（开源金工） | 原文是方法描述，不是可执行公式：交易行为类因子在行业内去极值+标准化后，按过去 12 期因子 ICIR 滚动加权 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `交易行为类因子在行业内去极值+标准化后，按过去 12 期因子 ICIR 滚动加权合成` | https://finance.sina.com.cn/roll/2026-12-02/doc-inka |
| `HM:可解释ML因子（XGBoost+SHAP 分解，A股）` | 可解释ML因子（XGBoost+SHAP 分解，A股） | 原文是方法描述，不是可执行公式：55 个公司特征输入 XGBoost，60 个月滚动窗口训练；用 TreeSHA | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `55 个公司特征输入 XGBoost，60 个月滚动窗口训练；用 TreeSHAP 把预测分解为可审计的因子贡献（行为/估值等）` | https://arxiv.org/abs/2606.12843 |
| `HM:Kronos 时序模型直接预测因子` | Kronos 时序模型直接预测因子 | 原文是方法描述，不是可执行公式：金融垂直领域时序大模型 Kronos 对个股未来收益做时序预测，取预测值作截面选 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `金融垂直领域时序大模型 Kronos 对个股未来收益做时序预测，取预测值作截面选股因子（原文：直接从时间序列预测观察）` | https://finance.sina.com.cn/stock/stockzmt/2026-12-1 |
| `HM:Kronos 向量回归因子` | Kronos 向量回归因子 | 原文是方法描述，不是可执行公式：用 Kronos 模型隐向量做回归（vector regression）预测未来 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `用 Kronos 模型隐向量做回归（vector regression）预测未来收益，取拟合值作截面因子` | https://finance.sina.com.cn/stock/stockzmt/2026-12-1 |
| `HM:行业12个月动量因子` | 行业12个月动量因子 | 原文是方法描述，不是可执行公式：行业过去 12 个月收益（中信一级行业层面横截面排序）（需要研究侧给出写法或落成 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `行业过去 12 个月收益（中信一级行业层面横截面排序）` | https://finance.sina.com.cn/stock/stockzmt/2026-12-0 |
| `HM:行业ROE同比改善因子` | 行业ROE同比改善因子 | 原文是方法描述，不是可执行公式：行业整体 ROE 的同比改善幅度（中信一级行业层面）（需要研究侧给出写法或落成字 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `行业整体 ROE 的同比改善幅度（中信一级行业层面）` | https://finance.sina.com.cn/stock/stockzmt/2026-12-0 |
| `HM:行业分析师预期3个月修正因子` | 行业分析师预期3个月修正因子 | 原文是方法描述，不是可执行公式：分析师一致预期（EPS/净利润）的 3 个月修正幅度，行业层面聚合（中信一级行业 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `分析师一致预期（EPS/净利润）的 3 个月修正幅度，行业层面聚合（中信一级行业）` | https://finance.sina.com.cn/stock/stockzmt/2026-12-0 |
| `HM:Amihud 非流动性因子（A股十分组）` | Amihud 非流动性因子（A股十分组） | 原文是方法描述，不是可执行公式：Amihud illiquidity＝/日收益/ / 日成交额，月度取均值后截面 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `Amihud illiquidity＝/日收益/ / 日成交额，月度取均值后截面排序，构建十分组组合` | https://doi.org/10.1145/3845872.3845883 |
| `HM:换手率流动性因子（A股十分组）` | 换手率流动性因子（A股十分组） | 原文是方法描述，不是可执行公式：月度换手率截面排序构建十分组组合（与 Amihud 并列的简单流动性代理）（需要 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `月度换手率截面排序构建十分组组合（与 Amihud 并列的简单流动性代理）` | https://doi.org/10.1145/3845872.3845883 |
| `HM:流动性复合得分因子` | 流动性复合得分因子 | 原文是方法描述，不是可执行公式：Amihud 与换手率等流动性指标的标准化复合得分，截面十分组（需要研究侧给出写 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `Amihud 与换手率等流动性指标的标准化复合得分，截面十分组` | https://doi.org/10.1145/3845872.3845883 |
| `HM:投资者因子 SophMinusOther（机构持仓）` | 投资者因子 SophMinusOther（机构持仓） | 原文是方法描述，不是可执行公式：对 10 类机构持仓做 PCA，取「成熟机构 − 其他机构」的持仓组合构建可交易 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `对 10 类机构持仓做 PCA，取「成熟机构 − 其他机构」的持仓组合构建可交易收益差（Betermier et al. 2025 方法）` | https://www.atlantis-press.com/article/126028794.pdf |
| `HM:Auto-Alpha 自动因子库（框架型）` | Auto-Alpha 自动因子库（框架型） | 原文是方法描述，不是可执行公式：从 120 篇研报出发自动构建初始因子库（32 个），演进到 105 个因子的快 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `从 120 篇研报出发自动构建初始因子库（32 个），演进到 105 个因子的快照；因子＝给定信息下对股票预期相对收益打分` | https://arxiv.org/abs/2611.25732 |
| `HM:AlphaRLM 文献驱动符号因子` | AlphaRLM 文献驱动符号因子 | 原文是方法描述，不是可执行公式：以文献为条件约束 LLM 生成符号化因子表达式，经 XGBoost 特征重要性筛 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `以文献为条件约束 LLM 生成符号化因子表达式，经 XGBoost 特征重要性筛选后进入收益预测与组合回测（剔除 A 股涨跌停股、扣交易成本` | https://arxiv.org/abs/2610.14959 |
| `HM:60特征 ML 随机折扣因子（SDF）` | 60特征 ML 随机折扣因子（SDF） | 原文是方法描述，不是可执行公式：用 60 个公司特征构建随机折扣因子（含对抗神经网络、收缩估计等 12 种 ML | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `用 60 个公司特征构建随机折扣因子（含对抗神经网络、收缩估计等 12 种 ML 口径），比较四因子模型与中国 A 股样本外表现` | https://research.cuhk.edu.hk/en/publications/beyond- |
| `HM:非经常性损益 NRGLs 因子` | 非经常性损益 NRGLs 因子 | 原文是方法描述，不是可执行公式：非经常性损益（non-recurring gains and losses）/  | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `非经常性损益（non-recurring gains and losses）/ 总资产，作为盈余质量的拆分项，横截面预测后续年度收益` | https://www.nber.org/papers/w35178 |
| `HM:SVR 多周期趋势因子（A股）` | SVR 多周期趋势因子（A股） | 原文是方法描述，不是可执行公式：以短、中、长三类移动平均训练支持向量回归（SVR），构造多周期趋势信号，按信号分 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `以短、中、长三类移动平均训练支持向量回归（SVR），构造多周期趋势信号，按信号分组做多空组合` | https://doi.org/10.1080/10293523.2026.2732362 |
| `HM:成长板 ML 收益预测因子` | 成长板 ML 收益预测因子 | 原文是方法描述，不是可执行公式：对科创板/创业板 A 股（含 ST）构造机器学习收益预测因子，按预测值分组做多空 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `对科创板/创业板 A 股（含 ST）构造机器学习收益预测因子，按预测值分组做多空（月度调仓、等权）` | https://doi.org/10.70267/fer.v3n8.131150 |
| `HM:成长板特质波动率因子` | 成长板特质波动率因子 | 原文是方法描述，不是可执行公式：以 FF-3 残差定义特质波动率，在科创/创业板样本内按残差波动率分组做多空（需 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `以 FF-3 残差定义特质波动率，在科创/创业板样本内按残差波动率分组做多空` | https://doi.org/10.70267/fer.v3n8.131150 |
| `HM:异常分析师覆盖度因子（A股）` | 异常分析师覆盖度因子（A股） | 原文是方法描述，不是可执行公式：异常分析师覆盖度＝实际覆盖数量相对预期的偏离（区分明星分析师与否），横截面预测未 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `异常分析师覆盖度＝实际覆盖数量相对预期的偏离（区分明星分析师与否），横截面预测未来股票收益` | https://doi.org/10.1016/j.pacfin.2026.103109 |
| `HM:显著性变化因子（A股）` | 显著性变化因子（A股） | 原文是方法描述，不是可执行公式：个股「显著性（salience）的变化」：以价格与成交的相对突出程度变化构造横截 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `个股「显著性（salience）的变化」：以价格与成交的相对突出程度变化构造横截面因子` | https://doi.org/10.1016/j.pacfin.2024.102319 |
| `HM:滚动日历增强成长因子 Growth_Cal_Roll` | 滚动日历增强成长因子 Growth_Cal_Roll | 原文是方法描述，不是可执行公式：每年年初根据过去六年同月表现确定各月高/低基数倾斜方向，动态调整成长因子的基数暴 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `每年年初根据过去六年同月表现确定各月高/低基数倾斜方向，动态调整成长因子的基数暴露` | https://www.fxbaogao.com/detail/5945784 |
| `HM:股票关联中心性因子 Katz` | 股票关联中心性因子 Katz | 原文是方法描述，不是可执行公式：以股票间收益率相关系数构造相似距离 d_ij = √(2(1-ρ_ij))，通过 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `以股票间收益率相关系数构造相似距离 d_ij = √(2(1-ρ_ij))，通过 Kruskal 最小生成树保留全市场连通骨架，再计算 Ka` | https://www.fxbaogao.com/detail/5962929 |
| `HM:行业盈利质量因子 单季度ROA 同比增量` | 行业盈利质量因子 单季度ROA 同比增量 | 原文是方法描述，不是可执行公式：单季度总资产净利率（ROA）同比增量（原文因子代码 qfa_roa_yoy），行 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `单季度总资产净利率（ROA）同比增量（原文因子代码 qfa_roa_yoy），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:行业盈利质量因子 销售净利率 TTM 环比增量` | 行业盈利质量因子 销售净利率 TTM 环比增量 | 原文是方法描述，不是可执行公式：销售净利率（TTM）环比增量（原文因子代码 netprofitmargin_tt | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `销售净利率（TTM）环比增量（原文因子代码 netprofitmargin_ttm_qoq），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:行业盈利质量因子 销售毛利率累计值同比增量` | 行业盈利质量因子 销售毛利率累计值同比增量 | 原文是方法描述，不是可执行公式：销售毛利率（累计值）同比增量（原文因子代码 grossprofitmargin_ | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `销售毛利率（累计值）同比增量（原文因子代码 grossprofitmargin_yoy），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:行业成长因子 营业收入 TTM 同比增长率增速` | 行业成长因子 营业收入 TTM 同比增长率增速 | 原文是方法描述，不是可执行公式：营业收入（TTM）同比增长率的增速（二阶变化）（原文因子代码 or_ttm2_y | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `营业收入（TTM）同比增长率的增速（二阶变化）（原文因子代码 or_ttm2_yoygr_qoq），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:行业财务杠杆因子 资产负债率同比增量` | 行业财务杠杆因子 资产负债率同比增量 | 原文是方法描述，不是可执行公式：资产负债率同比增量（负向，取反后使用）（原文因子代码 debttoassets_ | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `资产负债率同比增量（负向，取反后使用）（原文因子代码 debttoassets_yoy），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:行业营运效率因子 总资产周转率同比增量` | 行业营运效率因子 总资产周转率同比增量 | 原文是方法描述，不是可执行公式：总资产周转率同比增量（原文因子代码 assetsturn_yoy），行业层面聚合 | 原文是自然语言/建模流程，不是公式 → 需要研究侧给出可执行写法，或离线落成字段 | `总资产周转率同比增量（原文因子代码 assetsturn_yoy），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |

## 测试参考值生成失败（工程待修）（22 条）

| 因子 | 中文名 | 卡点 | 建议处置 | 原文公式（截断） | 出处 |
|---|---|---|---|---|---|
| `HM:WorldQuant Alpha#3` | WorldQuant Alpha#3 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `-1 * correlation(rank(OPEN), rank(VOLUME), 10)` | https://crm.htsc.com.cn/doc/2019/10750101/dae9cd9e-c |
| `HM:WorldQuant Alpha#50` | WorldQuant Alpha#50 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `-1 * ts_max(rank(correlation(rank(VOLUME), rank(VWAP), 5)), 5)` | https://crm.htsc.com.cn/doc/2019/10750101/dae9cd9e-c |
| `HM:WorldQuant Alpha#15` | WorldQuant Alpha#15 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `-1 * sum(rank(correlation(rank(HIGH), rank(VOLUME), 3)), 3)` | https://crm.htsc.com.cn/doc/2019/10750101/dae9cd9e-c |
| `HM:WorldQuant Alpha#68` | WorldQuant Alpha#68 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `((Ts_Rank(correlation(rank(high), rank(adv15), 8.91644), 13.9333) < ra` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#75` | WorldQuant Alpha#75 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `(rank(correlation(vwap, volume, 4.24304)) < rank(correlation(rank(low)` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#92` | WorldQuant Alpha#92 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `min(Ts_Rank(decay_linear(((((high + low) / 2) + close) < (low + open))` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#96` | WorldQuant Alpha#96 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `(max(Ts_Rank(decay_linear(correlation(rank(vwap), rank(volume), 3.8387` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#98` | WorldQuant Alpha#98 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `(rank(decay_linear(correlation(vwap, sum(adv5, 26.4719), 4.58418), 7.1` | https://arxiv.org/pdf/1601.00991 |
| `HM:国泰君安191 Alpha#093` | 国泰君安191 Alpha#093 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `-1*Rank(WMA(Corr(Rank($vwap,1),Rank($volume,1),5),14),4)` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#095` | 国泰君安191 Alpha#095 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `-1*Rank(WMA(Corr(Rank($high,1),Rank(Mean($volume,15),1),9),8),1)` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#105` | 国泰君安191 Alpha#105 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `-1*Corr(Rank($open,1),Rank($volume,1),10)` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#119` | 国泰君安191 Alpha#119 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `Rank(WMA(Corr($vwap,Sum(Mean($volume,5),26),5),7),1)-Rank(WMA(Rank(TsA` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#125` | 国泰君安191 Alpha#125 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `Rank(WMA(Corr($vwap,Mean($volume,17),5),6),1)*Rank(WMA(Rank(Corr(Rank(` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#141` | 国泰君安191 Alpha#141 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `-1*Rank(Corr(Rank($high,1),Rank(Mean($volume,15),1),9),1)` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#179` | 国泰君安191 Alpha#179 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `Rank(Corr($vwap,$volume,4),1)*Rank(Corr(Rank($low,1),Rank(Mean($volume` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:26日容量比率（VR）` | 26日容量比率（VR） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `VR($close, $volume, 26)` | 通达信 88 |
| `HM:12日容量比率（VR）` | 12日容量比率（VR） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `VR($close, $volume, 12)` | 通达信 88 |
| `HM:26日意愿指标（BR）` | 26日意愿指标（BR） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `BR($open, $close, $high, $low, 26)` | 通达信 88 |
| `HM:14日资金流量指标（MFI）` | 14日资金流量指标（MFI） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `MFI($close, $high, $low, $volume, 14)` | 通达信 88 |
| `HM:9日资金流量指标（MFI）` | 9日资金流量指标（MFI） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `MFI($close, $high, $low, $volume, 9)` | 通达信 88 |
| `HM:意愿指标（BR）` | 意愿指标（BR） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `BR($open, $close, $high, $low, 20)` | https://www.joinquant.com/help/api/help |
| `HM:容量比率（VR）` | 容量比率（VR） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试面板没产出有效点或含无穷值 → 调测试面板或补分母保护（工程项） | `VR($close, $volume, 20)` | https://www.joinquant.com/help/api/help |

## 写法待修（转录截断或结构不支持）（14 条）

| 因子 | 中文名 | 卡点 | 建议处置 | 原文公式（截断） | 出处 |
|---|---|---|---|---|---|
| `HM:固定日历增强成长因子 Growth_Cal_LHN` | 固定日历增强成长因子 Growth_Cal_LHN | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `在原始成长因子 Growth（累计归母净利润同比增速+利润水位）基础上，按月调整基数暴露：2、9、11月偏向低基数组，1、6月偏向高基数组，` | https://www.fxbaogao.com/detail/5945784 |
| `HM:ETF流量价格冲击反转因子 EFPI10` | ETF流量价格冲击反转因子 EFPI10 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `EFPI10 = ERFS10 × Amihud × (1/ln(MktCap))，其中 ERFS10 为过去 10 日 ETF 净申赎穿透` | https://www.fxbaogao.com/detail/5955657 |
| `HM:WorldQuant Alpha#97` | WorldQuant Alpha#97 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `((rank(decay_linear(delta(IndNeutralize(((low * 0.721001) + (vwap * (1` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#73` | WorldQuant Alpha#73 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `(max(rank(decay_linear(delta(vwap, 4.72775), 2.91864)), Ts_Rank(decay_` | https://arxiv.org/pdf/1601.00991 |
| `HM:ViT 视觉模型 K线因子` | ViT 视觉模型 K线因子 | E_SYNTAX: invalid syntax. Perhaps you forgot a comma? | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `将 K 线图作为图像输入视觉 Transformer（ViT），以模型输出构建选股因子（作为 Kronos 的对照基线）` | https://finance.sina.com.cn/stock/stockzmt/2026-12-1 |
| `HM:盈利-现金流-应计分解因子（A股）` | 盈利-现金流-应计分解因子（A股） | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `把净利润 E 分解为经营现金流 OCF、应计 Accruals 与非经常性损益 NRGLs，分别以 Fama-MacBeth 回归预测次年股` | https://www.nber.org/papers/w35178 |
| `HM:个股收益共振因子 PC1` | 个股收益共振因子 PC1 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `基于收益加权二阶矩矩阵 M = Σ(r_t × r_t^T × /r_m,t/) 提取第一主成分载荷，衡量主要共同收益模式对个股收益变化的解` | https://www.fxbaogao.com/detail/5962929 |
| `HM:行业盈利质量因子 ROE_TTM 环比增量` | 行业盈利质量因子 ROE_TTM 环比增量 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `净资产收益率（TTM）环比增量，行业层面市值加权（原文因子代码 roe_ttm_qoq），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:行业成长因子 归母净利润累计值同比增长率增速` | 行业成长因子 归母净利润累计值同比增长率增速 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `归母净利润（累计值）同比增长率的增速（原文因子代码 np_belongto_parcomsh_yoygr_qoq），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:WorldQuant Alpha#60` | WorldQuant Alpha#60 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `(0 - (1 * ((2 * scale(rank(((((close - low) - (high - close)) / (high ` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#86` | WorldQuant Alpha#86 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `((Ts_Rank(correlation(close, sum(adv20, 14.7444), 6.00049), 20.4195) <` | https://arxiv.org/pdf/1601.00991 |
| `HM:国泰君安191 Alpha#069` | 国泰君安191 Alpha#069 | E_SYNTAX: expression cannot contain assignment, perhaps  | 写法未显式化 | `If(Sum(If($open<=Ref($open,1),0,Greater($high-$open,$open-Ref($open,1)` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#157` | 国泰君安191 Alpha#157 | E_SYNTAX: unmatched ')' | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Less(Rank(Rank(Log(Sum(Min(Rank(Rank(-1*Rank(Delta($close-$open,5),1))` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:非线性规模因子（NLIZE）` | 非线性规模因子（NLIZE） | E_SYNTAX: 不支持的语法节点 List | 用了 `List` 这类结构 → 改成 `if_else` / 比较运算，或拆成多条 | `residualize(size^3, [size])` | Barra CNE5 |

## 缺字段 / 字段名不认（13 条）

| 因子 | 中文名 | 卡点 | 建议处置 | 原文公式（截断） | 出处 |
|---|---|---|---|---|---|
| `HM:WorldQuant Alpha#58` | WorldQuant Alpha#58 | 未登记字段：sector | 要行业细分数据的行业分类（一级 industry 已有，细分行业没有）→ 接入数据或改用 industry | `(-1 * Ts_Rank(decay_linear(correlation(IndNeutralize(vwap, IndClass.se` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#82` | WorldQuant Alpha#82 | 未登记字段：sector | 要行业细分数据的行业分类（一级 industry 已有，细分行业没有）→ 接入数据或改用 industry | `(min(rank(decay_linear(delta(open, 1.46063), 14.8717)), Ts_Rank(decay_` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#76` | WorldQuant Alpha#76 | 未登记字段：sector | 要行业细分数据的行业分类（一级 industry 已有，细分行业没有）→ 接入数据或改用 industry | `(max(rank(decay_linear(delta(vwap, 1.24383), 11.8259)), Ts_Rank(decay_` | https://arxiv.org/pdf/1601.00991 |
| `HM:营业收入同比增长率` | 营业收入同比增长率 | 未登记字段：revenue_yoy | 营业收入同比：需要收入同比字段（本库有 np_yoy 可参考口径） | `revenue_yoy` | Quant API 月频（RQData） |
| `HM:每股收益同比增长率` | 每股收益同比增长率 | 未登记字段：eps_yoy | 每股收益同比：需要 eps 的同比字段或两期报表数据 | `eps_yoy` | Quant API 月频（RQData） |
| `HM:WorldQuant Alpha#48` | WorldQuant Alpha#48 | 未登记字段：subindustry | 同上：需要细分行业分类数据 | `(indneutralize(((correlation(delta(close, 1), delta(delay(close, 1), 1` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#67` | WorldQuant Alpha#67 | 未登记字段：sector, subindustry | 同上：需要细分行业分类数据；要行业细分数据的行业分类（一级 industry 已有，细分行业没有）→ 接入数据或改用 industry | `((rank((high - ts_min(high, 2.14593)))^rank(correlation(IndNeutralize(` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#79` | WorldQuant Alpha#79 | 未登记字段：sector | 要行业细分数据的行业分类（一级 industry 已有，细分行业没有）→ 接入数据或改用 industry | `(rank(delta(IndNeutralize(((close * 0.60733) + (open * (1 - 0.60733)))` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#90` | WorldQuant Alpha#90 | 未登记字段：subindustry | 同上：需要细分行业分类数据 | `((rank((close - ts_max(close, 4.66719)))^Ts_Rank(correlation(IndNeutra` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#100` | WorldQuant Alpha#100 | 未登记字段：subindustry | 同上：需要细分行业分类数据 | `(0 - (1 * (((1.5 * scale(indneutralize(indneutralize(rank(((((close - ` | https://arxiv.org/pdf/1601.00991 |
| `HM:规模因子（SIZE）` | 规模因子（SIZE） | 未登记字段：total_shares | 总股本字段（本库只有 float_shares）→ 接入数据或改用流通股本并写明口径 | `ln(close * total_shares)` | Barra CNE5 |
| `HM:流动性因子（LIQUIDITY）` | 流动性因子（LIQUIDITY） | 未登记字段：w1, w2, w3 | 加权和的权重未给出 → 权重需显式（复合因子的权重是研究侧决定）；同 w1：权重需显式 | `w1*log(avg_turnover_21d) + w2*log(avg_turnover_60d) + w3*log(avg_turno` | Barra CNE5 |
| `HM:特质残差波动率因子（RESVOL）` | 特质残差波动率因子（RESVOL） | 未登记字段：residual_return | 未归类字段：residual_return（需回原文确认口径） | `std(residual_return, 60) where residual from style/industry regression` | Barra CNE5 |

## 缺算子（多为模型类）（9 条）

| 因子 | 中文名 | 卡点 | 建议处置 | 原文公式（截断） | 出处 |
|---|---|---|---|---|---|
| `HM:深度学习全频段融合因子` | 深度学习全频段融合因子 | 未登记算子：dl_predict | 深度模型推理：离线算成字段再引用，不补算子 | `GRU/GAN/Transformer 对高频+低频量价端到端挖掘，月度/周度输出信号` | https://stock.finance.sina.com.cn/stock/go.php/vRepo |
| `HM:Score_v5 深度学习因子` | Score_v5 深度学习因子 | 未登记算子：dl_predict | 深度模型推理：离线算成字段再引用，不补算子 | `未见公开公式（深度学习打分模型）` | https://hanming-c.github.io/factor-lit/pdf/券商研报_华源证券 |
| `HM:GAN_GRU 因子` | GAN_GRU 因子 | 未登记算子：dl_predict | 深度模型推理：离线算成字段再引用，不补算子 | `GAN+GRU 合成选股因子` | https://stock.finance.sina.com.cn/stock/go.php/vRepo |
| `HM:VolSDEFactor 符号波动率因子` | VolSDEFactor 符号波动率因子 | 未登记算子：sde_vol, symbolic_regression | `sde_vol, symbolic_regression` 先确认是模型、字段还是真算子 | `符号回归生成公式 + 随机波动率(OU)参数化` | https://arxiv.org/abs/2612.03947 |
| `HM:宏观新闻跳跃风险因子` | 宏观新闻跳跃风险因子 | 未登记算子：fama_macbeth | 横截面回归流程：属验证器/研究流程，不是逐行算子 | `高频跳跃事件 + LLM新闻分类 → 年度再平衡 Fama-MacBeth 因子组合` | https://arxiv.org/abs/2604.13458 |
| `HM:预期特质波动率 Expected IVOL` | 预期特质波动率 Expected IVOL | 未登记算子：expected_component | 一致预期分解：需要分析师预期数据与模型估计 | `已实现IVOL分解为样本外预测分量(expected)+暂时分量` | https://doi.org/10.2139/ssrn.7731819 |
| `HM:债券信号股票因子` | 债券信号股票因子 | 未登记算子：map_to_equity, pca | `map_to_equity, pca` 先确认是模型、字段还是真算子 | `26个债券特征排序组合的共同变动 → 映射至发行人股票` | https://doi.org/10.2139/ssrn.7527218 |
| `HM:行业低自由流通换手因子` | 行业低自由流通换手因子 | 未登记算子：行业成分股按自由cap加权的turn | `行业成分股按自由cap加权的turn` 先确认是模型、字段还是真算子 | `行业成分股按自由流通市值加权的换手率（取低值方向，中信一级行业层面）` | https://finance.sina.com.cn/stock/stockzmt/2026-12-0 |
| `HM:20日资金流（Money Flow）` | 20日资金流（Money Flow） | 未登记算子：MoneyFlow | 口径待确认（见指标表 needs_confirm） | `MoneyFlow($close, $volume, $vwap, 20)` | https://www.joinquant.com/help/api/help |
