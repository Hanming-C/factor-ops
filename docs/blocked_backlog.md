# 剩余卡点清单：字段 / 写法 / 算子（自动生成）

字典：`/Users/hanmingcui/Desktop/quant_research/site/factor-db/data/dictionary.csv`，共 1125 条。

窗口/参数那一类在 `docs/window_backlog.md`；本清单是其余三类。分组与建议都是机械判据（按编译器状态与字段名/算子名对照），**需要研究侧给口径的条目已逐条标出**。

| 分组 | 条数 |
|---|---:|
| 写法未显式化（原文不是可执行表达式） | 74 |
| 缺字段 / 字段名不认 | 17 |
| 其它 | 14 |
| 缺算子（多为模型类） | 14 |

## 写法未显式化（原文不是可执行表达式）（74 条）

| 因子 | 中文名 | 卡点 | 建议处置 | 原文公式（截断） | 出处 |
|---|---|---|---|---|---|
| `HM:固定日历增强成长因子 Growth_Cal_LHN` | 固定日历增强成长因子 Growth_Cal_LHN | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `在原始成长因子 Growth（累计归母净利润同比增速+利润水位）基础上，按月调整基数暴露：2、9、11月偏向低基数组，1、6月偏向高基数组，` | https://www.fxbaogao.com/detail/5945784 |
| `HM:交易行为合成因子（开源金工）` | 交易行为合成因子（开源金工） | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `交易行为类因子在行业内去极值+标准化后，按过去 12 期因子 ICIR 滚动加权合成` | https://finance.sina.com.cn/roll/2026-12-02/doc-inka |
| `HM:ETF流量价格冲击反转因子 EFPI10` | ETF流量价格冲击反转因子 EFPI10 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `EFPI10 = ERFS10 × Amihud × (1/ln(MktCap))，其中 ERFS10 为过去 10 日 ETF 净申赎穿透` | https://www.fxbaogao.com/detail/5955657 |
| `HM:可解释ML因子（XGBoost+SHAP 分解，A股）` | 可解释ML因子（XGBoost+SHAP 分解，A股） | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `55 个公司特征输入 XGBoost，60 个月滚动窗口训练；用 TreeSHAP 把预测分解为可审计的因子贡献（行为/估值等）` | https://arxiv.org/abs/2606.12843 |
| `HM:WorldQuant Alpha#97` | WorldQuant Alpha#97 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `((rank(decay_linear(delta(IndNeutralize(((low * 0.721001) + (vwap * (1` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#73` | WorldQuant Alpha#73 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `(max(rank(decay_linear(delta(vwap, 4.72775), 2.91864)), Ts_Rank(decay_` | https://arxiv.org/pdf/1601.00991 |
| `HM:Kronos 时序模型直接预测因子` | Kronos 时序模型直接预测因子 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `金融垂直领域时序大模型 Kronos 对个股未来收益做时序预测，取预测值作截面选股因子（原文：直接从时间序列预测观察）` | https://finance.sina.com.cn/stock/stockzmt/2026-12-1 |
| `HM:Kronos 向量回归因子` | Kronos 向量回归因子 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `用 Kronos 模型隐向量做回归（vector regression）预测未来收益，取拟合值作截面因子` | https://finance.sina.com.cn/stock/stockzmt/2026-12-1 |
| `HM:ViT 视觉模型 K线因子` | ViT 视觉模型 K线因子 | E_SYNTAX: invalid syntax. Perhaps you forgot a comma? | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `将 K 线图作为图像输入视觉 Transformer（ViT），以模型输出构建选股因子（作为 Kronos 的对照基线）` | https://finance.sina.com.cn/stock/stockzmt/2026-12-1 |
| `HM:行业12个月动量因子` | 行业12个月动量因子 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `行业过去 12 个月收益（中信一级行业层面横截面排序）` | https://finance.sina.com.cn/stock/stockzmt/2026-12-0 |
| `HM:行业ROE同比改善因子` | 行业ROE同比改善因子 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `行业整体 ROE 的同比改善幅度（中信一级行业层面）` | https://finance.sina.com.cn/stock/stockzmt/2026-12-0 |
| `HM:行业分析师预期3个月修正因子` | 行业分析师预期3个月修正因子 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `分析师一致预期（EPS/净利润）的 3 个月修正幅度，行业层面聚合（中信一级行业）` | https://finance.sina.com.cn/stock/stockzmt/2026-12-0 |
| `HM:Amihud 非流动性因子（A股十分组）` | Amihud 非流动性因子（A股十分组） | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `Amihud illiquidity＝/日收益/ / 日成交额，月度取均值后截面排序，构建十分组组合` | https://doi.org/10.1145/3845872.3845883 |
| `HM:换手率流动性因子（A股十分组）` | 换手率流动性因子（A股十分组） | E_SYNTAX: invalid syntax. Perhaps you forgot a comma? | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `月度换手率截面排序构建十分组组合（与 Amihud 并列的简单流动性代理）` | https://doi.org/10.1145/3845872.3845883 |
| `HM:流动性复合得分因子` | 流动性复合得分因子 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `Amihud 与换手率等流动性指标的标准化复合得分，截面十分组` | https://doi.org/10.1145/3845872.3845883 |
| `HM:投资者因子 SophMinusOther（机构持仓）` | 投资者因子 SophMinusOther（机构持仓） | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `对 10 类机构持仓做 PCA，取「成熟机构 − 其他机构」的持仓组合构建可交易收益差（Betermier et al. 2025 方法）` | https://www.atlantis-press.com/article/126028794.pdf |
| `HM:Auto-Alpha 自动因子库（框架型）` | Auto-Alpha 自动因子库（框架型） | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `从 120 篇研报出发自动构建初始因子库（32 个），演进到 105 个因子的快照；因子＝给定信息下对股票预期相对收益打分` | https://arxiv.org/abs/2611.25732 |
| `HM:AlphaRLM 文献驱动符号因子` | AlphaRLM 文献驱动符号因子 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `以文献为条件约束 LLM 生成符号化因子表达式，经 XGBoost 特征重要性筛选后进入收益预测与组合回测（剔除 A 股涨跌停股、扣交易成本` | https://arxiv.org/abs/2610.14959 |
| `HM:60特征 ML 随机折扣因子（SDF）` | 60特征 ML 随机折扣因子（SDF） | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `用 60 个公司特征构建随机折扣因子（含对抗神经网络、收缩估计等 12 种 ML 口径），比较四因子模型与中国 A 股样本外表现` | https://research.cuhk.edu.hk/en/publications/beyond- |
| `HM:盈利-现金流-应计分解因子（A股）` | 盈利-现金流-应计分解因子（A股） | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `把净利润 E 分解为经营现金流 OCF、应计 Accruals 与非经常性损益 NRGLs，分别以 Fama-MacBeth 回归预测次年股` | https://www.nber.org/papers/w35178 |
| `HM:非经常性损益 NRGLs 因子` | 非经常性损益 NRGLs 因子 | E_SYNTAX: invalid syntax. Perhaps you forgot a comma? | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `非经常性损益（non-recurring gains and losses）/ 总资产，作为盈余质量的拆分项，横截面预测后续年度收益` | https://www.nber.org/papers/w35178 |
| `HM:SVR 多周期趋势因子（A股）` | SVR 多周期趋势因子（A股） | E_SYNTAX: 不支持的语法节点 Tuple | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `以短、中、长三类移动平均训练支持向量回归（SVR），构造多周期趋势信号，按信号分组做多空组合` | https://doi.org/10.1080/10293523.2026.2732362 |
| `HM:成长板 ML 收益预测因子` | 成长板 ML 收益预测因子 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `对科创板/创业板 A 股（含 ST）构造机器学习收益预测因子，按预测值分组做多空（月度调仓、等权）` | https://doi.org/10.70267/fer.v3n8.131150 |
| `HM:成长板特质波动率因子` | 成长板特质波动率因子 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `以 FF-3 残差定义特质波动率，在科创/创业板样本内按残差波动率分组做多空` | https://doi.org/10.70267/fer.v3n8.131150 |
| `HM:异常分析师覆盖度因子（A股）` | 异常分析师覆盖度因子（A股） | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `异常分析师覆盖度＝实际覆盖数量相对预期的偏离（区分明星分析师与否），横截面预测未来股票收益` | https://doi.org/10.1016/j.pacfin.2026.103109 |
| `HM:显著性变化因子（A股）` | 显著性变化因子（A股） | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `个股「显著性（salience）的变化」：以价格与成交的相对突出程度变化构造横截面因子` | https://doi.org/10.1016/j.pacfin.2024.102319 |
| `HM:滚动日历增强成长因子 Growth_Cal_Roll` | 滚动日历增强成长因子 Growth_Cal_Roll | E_SYNTAX: 不支持的语法节点 Tuple | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `每年年初根据过去六年同月表现确定各月高/低基数倾斜方向，动态调整成长因子的基数暴露` | https://www.fxbaogao.com/detail/5945784 |
| `HM:个股收益共振因子 PC1` | 个股收益共振因子 PC1 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `基于收益加权二阶矩矩阵 M = Σ(r_t × r_t^T × /r_m,t/) 提取第一主成分载荷，衡量主要共同收益模式对个股收益变化的解` | https://www.fxbaogao.com/detail/5962929 |
| `HM:股票关联中心性因子 Katz` | 股票关联中心性因子 Katz | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `以股票间收益率相关系数构造相似距离 d_ij = √(2(1-ρ_ij))，通过 Kruskal 最小生成树保留全市场连通骨架，再计算 Ka` | https://www.fxbaogao.com/detail/5962929 |
| `HM:行业盈利质量因子 ROE_TTM 环比增量` | 行业盈利质量因子 ROE_TTM 环比增量 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `净资产收益率（TTM）环比增量，行业层面市值加权（原文因子代码 roe_ttm_qoq），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:行业盈利质量因子 单季度ROA 同比增量` | 行业盈利质量因子 单季度ROA 同比增量 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `单季度总资产净利率（ROA）同比增量（原文因子代码 qfa_roa_yoy），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:行业盈利质量因子 销售净利率 TTM 环比增量` | 行业盈利质量因子 销售净利率 TTM 环比增量 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `销售净利率（TTM）环比增量（原文因子代码 netprofitmargin_ttm_qoq），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:行业盈利质量因子 销售毛利率累计值同比增量` | 行业盈利质量因子 销售毛利率累计值同比增量 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `销售毛利率（累计值）同比增量（原文因子代码 grossprofitmargin_yoy），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:行业成长因子 营业收入 TTM 同比增长率增速` | 行业成长因子 营业收入 TTM 同比增长率增速 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `营业收入（TTM）同比增长率的增速（二阶变化）（原文因子代码 or_ttm2_yoygr_qoq），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:行业成长因子 归母净利润累计值同比增长率增速` | 行业成长因子 归母净利润累计值同比增长率增速 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `归母净利润（累计值）同比增长率的增速（原文因子代码 np_belongto_parcomsh_yoygr_qoq），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:行业财务杠杆因子 资产负债率同比增量` | 行业财务杠杆因子 资产负债率同比增量 | E_SYNTAX: invalid syntax. Perhaps you forgot a comma? | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `资产负债率同比增量（负向，取反后使用）（原文因子代码 debttoassets_yoy），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:行业营运效率因子 总资产周转率同比增量` | 行业营运效率因子 总资产周转率同比增量 | E_SYNTAX: invalid syntax. Perhaps you forgot a comma? | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `总资产周转率同比增量（原文因子代码 assetsturn_yoy），行业层面聚合后做截面排序` | https://crm.htsc.com.cn/doc/2018/10750101/d99df48b-8 |
| `HM:WorldQuant Alpha#33` | WorldQuant Alpha#33 | 非单因子表达式：E_SYNTAX: 只支持 + - * / | 含不支持的运算符（如自定义符号）→ 改成四则与幂次写法 | `rank((-1 * ((1 - (open / close))^1)))` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#41` | WorldQuant Alpha#41 | 非单因子表达式：E_SYNTAX: 只支持 + - * / | 含不支持的运算符（如自定义符号）→ 改成四则与幂次写法 | `((high * low)^0.5 - vwap)` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#54` | WorldQuant Alpha#54 | 非单因子表达式：E_SYNTAX: 只支持 + - * / | 含不支持的运算符（如自定义符号）→ 改成四则与幂次写法 | `((-1 * ((low - close) * (open^5))) / ((low - high) * (close^5)))` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#60` | WorldQuant Alpha#60 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `(0 - (1 * ((2 * scale(rank(((((close - low) - (high - close)) / (high ` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#86` | WorldQuant Alpha#86 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `((Ts_Rank(correlation(close, sum(adv20, 14.7444), 6.00049), 20.4195) <` | https://arxiv.org/pdf/1601.00991 |
| `HM:国泰君安191 Alpha#003` | 国泰君安191 Alpha#003 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Sum(If($close>Ref($close,1), $close-Less($low,Ref($close,1)), If($clos` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#004` | 国泰君安191 Alpha#004 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `If(Mean($close,8)+Std($close,8)<Mean($close,2), -1, If(Mean($close,2)<` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#010` | 国泰君安191 Alpha#010 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Rank(Max(Power(If($close/Ref($close,1)-1<0, Std($close/Ref($close,1)-1` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#019` | 国泰君安191 Alpha#019 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `If($close<Ref($close,5), ($close-Ref($close,5))/Ref($close,5), If($clo` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#023` | 国泰君安191 Alpha#023 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `SMA(If($close>Ref($close,1), Std($close,20), 0), 20, 1)/(SMA(If($close` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#038` | 国泰君安191 Alpha#038 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `If(Mean($high,20)<$high, -1*Delta($high,2), 0)` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#040` | 国泰君安191 Alpha#040 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Sum(If($close>Ref($close,1), $volume, 0), 26)/(Sum(If($close<=Ref($clo` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#043` | 国泰君安191 Alpha#043 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Sum(If($close>Ref($close,1), $volume, If($close<Ref($close,1), -$volum` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#049` | 国泰君安191 Alpha#049 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Sum(If($high+$low>=Ref($high,1)+Ref($low,1), 0, Greater(Abs($high-Ref(` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#059` | 国泰君安191 Alpha#059 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Sum(If($close>Ref($close,1), $volume, If($close<Ref($close,1), -$volum` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#069` | 国泰君安191 Alpha#069 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `If(Sum(If($open<=Ref($open,1),0,Greater($high-$open,$open-Ref($open,1)` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#098` | 国泰君安191 Alpha#098 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `If(Delta(Mean($close,100),100)/Ref($close,100)<=0.05, -1*($close-Min($` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#112` | 国泰君安191 Alpha#112 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `(Sum(If($close>Ref($close,1),$volume,0),12)-Sum(If($close<Ref($close,1` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#114` | 国泰君安191 Alpha#114 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Rank(Ref(Power(If($close/Ref($close,1)-1<0, Std($close/Ref($close,1)-1` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#128` | 国泰君安191 Alpha#128 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `100-(100/(1+Sum(If(($high+$low+$close)>Ref(($high+$low+$close),1),Grea` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#129` | 国泰君安191 Alpha#129 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Sum(If($close<Ref($close,1), Abs($close-Ref($close,1)), 0), 12)` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#143` | 国泰君安191 Alpha#143 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `If($close>Ref($close,1), ($close-Ref($close,1))/Ref($close,1), 1/Mean(` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#144` | 国泰君安191 Alpha#144 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Sum(If($close<Ref($close,1), Abs($close/Ref($close,1)-1)/(Amount()+1e-` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#157` | 国泰君安191 Alpha#157 | E_SYNTAX: unmatched ')' | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Less(Rank(Rank(Log(Sum(Min(Rank(Rank(-1*Rank(Delta($close-$open,5),1))` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#163` | 国泰君安191 Alpha#163 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Rank(Power(If($close>Ref($close,1), Std($close,20), 0), 2), 1)` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#164` | 国泰君安191 Alpha#164 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `SMA(If($close>Ref($close,1), 1/($close-Ref($close,1)+1e-12), 1-Less(1,` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#174` | 国泰君安191 Alpha#174 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `SMA(If($close<Ref($close,1), Std($close,20), 0), 20, 1)` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#181` | 国泰君安191 Alpha#181 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Sum(If($close>Ref($close,1), $volume, 0), 20)/Mean($volume,20)` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#187` | 国泰君安191 Alpha#187 | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `Sum(If($open>Ref($open,1), 0, Greater($open-Ref($open,1),Abs($open-Ref` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:动量因子（MOMENTUM）` | 动量因子（MOMENTUM） | E_SYNTAX: invalid decimal literal | 写法未显式化 | `sum(returns, 12M) - sum(returns, 1M)` | Barra CNE5 |
| `HM:成长因子（GROWTH）` | 成长因子（GROWTH） | E_SYNTAX: invalid syntax. Perhaps you forgot a comma? | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `net_profit_yoy (composite of growth metrics)` | Barra CNE5 |
| `HM:非线性规模因子（NLIZE）` | 非线性规模因子（NLIZE） | E_SYNTAX: 不支持的语法节点 List | 用了 `List` 这类结构 → 改成 `if_else` / 比较运算，或拆成多条 | `residualize(size^3, [size])` | Barra CNE5 |
| `HM:特质残差波动率因子（RESVOL）` | 特质残差波动率因子（RESVOL） | E_SYNTAX: invalid syntax | 括号或逗号不配对 → 回原文补全写法（多为转录时丢了半个括号） | `std(residual_return, 60) where residual from style/industry regression` | Barra CNE5 |
| `HM:换手率` | 换手率 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `换手率 = 成交量 / 流通股本 × 100%` | JQ/GM 风格族 |
| `HM:5日与120日平均换手率之比` | 5日与120日平均换手率之比 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `5日平均换手率 / 120日平均换手率，反映短期交易活跃度变化` | JQ/GM 风格族 |
| `HM:20日与120日平均换手率之比` | 20日与120日平均换手率之比 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `20日平均换手率 / 120日平均换手率` | JQ/GM 风格族 |
| `HM:40日平均换手率` | 40日平均换手率 | E_SYNTAX: invalid syntax | 原文是方法/文字描述，不是公式 → 需要研究侧给出可执行写法或落成字段 | `过去40个市场交易日换手率的算术平均值，含当日，足40个有效值；百分数口径` | JQ/GM 风格族 |

## 缺字段 / 字段名不认（17 条）

| 因子 | 中文名 | 卡点 | 建议处置 | 原文公式（截断） | 出处 |
|---|---|---|---|---|---|
| `HM:对数成交额` | 对数成交额 | 未登记字段：avg_amount_1m | 写成 `ts_mean(amount, 21)` | `log(avg_amount_1m)` | Quant API 月频（RQData） |
| `HM:1月反转` | 1月反转 | 未登记字段：ret_1m | 写成 `close / delay(close, 21) - 1`（同族条目 1 月窗口就是 21 天） | `-ret_1m` | Quant API 月频（RQData） |
| `HM:波动率收敛比` | 波动率收敛比 | 未登记字段：volatility_1m, volatility_3m | 写成 `ts_std(returns, 21) * sqrt(252)`；写成 `ts_std(returns, 63) * sqrt(252)` | `volatility_1m / volatility_3m` | Quant API 月频（RQData） |
| `HM:波动率调整动量` | 波动率调整动量 | 未登记字段：ret_3m, volatility_3m | 写成 `close / delay(close, 63) - 1`（3 月 = 63 天）；写成 `ts_std(returns, 63) * sqrt(252)` | `ret_3m / volatility_3m` | Quant API 月频（RQData） |
| `HM:14日相对强弱指标（RSI）` | 14日相对强弱指标（RSI） | 未登记字段：down_move, up_move | RSI 的上涨幅度：写成 `max(delta(close, 1), 0)`；RSI 的下跌幅度：写成 `max(-delta(close, 1), 0)` | `100 - 100 / (1 + mean(up_move, 14) / mean(down_move, 14))` | Quant API 月频（RQData） |
| `HM:布林带位置` | 布林带位置 | 未登记字段：bollinger_lower_20_2, bollinger_upper_20_2 | 布林带上轨：用指标展开 `BOLL_UP(close, 20, 2)`；布林带下轨：用指标展开 `BOLL_DN(close, 20, 2)` | `(close - bollinger_lower_20_2) / (bollinger_upper_20_2 - bollinger_low` | Quant API 月频（RQData） |
| `HM:营业收入同比增长率` | 营业收入同比增长率 | 未登记字段：revenue_yoy | 营业收入同比：需要收入同比字段（本库有 np_yoy 可参考口径） | `revenue_yoy` | Quant API 月频（RQData） |
| `HM:净利润同比增长率` | 净利润同比增长率 | 未登记字段：profit_yoy | 净利润同比：可直接用已登记的 `np_yoy` | `profit_yoy` | Quant API 月频（RQData） |
| `HM:每股收益同比增长率` | 每股收益同比增长率 | 未登记字段：eps_yoy | 每股收益同比：需要 eps 的同比字段或两期报表数据 | `eps_yoy` | Quant API 月频（RQData） |
| `HM:WorldQuant Alpha#48` | WorldQuant Alpha#48 | 未登记字段：subindustry | 同上：需要细分行业分类数据 | `(indneutralize(((correlation(delta(close, 1), delta(delay(close, 1), 1` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#100` | WorldQuant Alpha#100 | 未登记字段：subindustry | 同上：需要细分行业分类数据 | `(0 - (1 * (((1.5 * scale(indneutralize(indneutralize(rank(((((close - ` | https://arxiv.org/pdf/1601.00991 |
| `HM:规模因子（SIZE）` | 规模因子（SIZE） | 未登记字段：total_shares | 总股本字段（本库只有 float_shares）→ 接入数据或改用流通股本并写明口径 | `ln(close * total_shares)` | Barra CNE5 |
| `HM:流动性因子（LIQUIDITY）` | 流动性因子（LIQUIDITY） | 未登记字段：avg_turnover_21d, avg_turnover_252d, avg_turnover_ | 写成 `ts_mean(turn, 21)`；写成 `ts_mean(turn, 252)`；写成 `ts_mean(turn, 60)`；加权和的权重未给出 → 权重需显式（复合 | `w1*log(avg_turnover_21d) + w2*log(avg_turnover_60d) + w3*log(avg_turno` | Barra CNE5 |
| `HM:5日平均换手率` | 5日平均换手率 | 未登记字段：过去5个交易日换手率的算术平均值 | 未归类字段：过去5个交易日换手率的算术平均值（需回原文确认口径） | `过去5个交易日换手率的算术平均值` | JQ/GM 风格族 |
| `HM:20日平均换手率（JQ/GM 风格因子体系）` | 20日平均换手率（JQ/GM 风格因子体系） | 未登记字段：过去20个交易日换手率的算术平均值 | 未归类字段：过去20个交易日换手率的算术平均值（需回原文确认口径） | `过去20个交易日换手率的算术平均值` | JQ/GM 风格族 |
| `HM:60日平均换手率` | 60日平均换手率 | 未登记字段：过去60个交易日换手率的算术平均值 | 未归类字段：过去60个交易日换手率的算术平均值（需回原文确认口径） | `过去60个交易日换手率的算术平均值` | JQ/GM 风格族 |
| `HM:120日平均换手率` | 120日平均换手率 | 未登记字段：过去120个交易日换手率的算术平均值 | 未归类字段：过去120个交易日换手率的算术平均值（需回原文确认口径） | `过去120个交易日换手率的算术平均值` | JQ/GM 风格族 |

## 其它（14 条）

| 因子 | 中文名 | 卡点 | 建议处置 | 原文公式（截断） | 出处 |
|---|---|---|---|---|---|
| `HM:WorldQuant Alpha#3` | WorldQuant Alpha#3 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `-1 * correlation(rank(OPEN), rank(VOLUME), 10)` | https://crm.htsc.com.cn/doc/2019/10750101/dae9cd9e-c |
| `HM:WorldQuant Alpha#55` | WorldQuant Alpha#55 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `-1 * correlation(rank((CLOSE - ts_min(LOW, 12)) / (ts_max(HIGH, 12) - ` | https://crm.htsc.com.cn/doc/2019/10750101/dae9cd9e-c |
| `HM:WorldQuant Alpha#44` | WorldQuant Alpha#44 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `-1 * correlation(HIGH, rank(VOLUME), 5)` | https://crm.htsc.com.cn/doc/2019/10750101/dae9cd9e-c |
| `HM:WorldQuant Alpha#50` | WorldQuant Alpha#50 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `-1 * ts_max(rank(correlation(rank(VOLUME), rank(VWAP), 5)), 5)` | https://crm.htsc.com.cn/doc/2019/10750101/dae9cd9e-c |
| `HM:WorldQuant Alpha#15` | WorldQuant Alpha#15 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `-1 * sum(rank(correlation(rank(HIGH), rank(VOLUME), 3)), 3)` | https://crm.htsc.com.cn/doc/2019/10750101/dae9cd9e-c |
| `HM:WorldQuant Alpha#27` | WorldQuant Alpha#27 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `((0.5 < rank((sum(correlation(rank(volume), rank(vwap), 6), 2) / 2.0))` | https://arxiv.org/pdf/1601.00991 |
| `HM:WorldQuant Alpha#2` | WorldQuant Alpha#2 | 未能生成测试参考值：测试输入无有效点，需核对预热长度或计算定义 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `(-1 * correlation(rank(delta(log(volume), 2)), rank(((close - open) / ` | https://arxiv.org/pdf/1601.00991 |
| `HM:26日容量比率（VR）` | 26日容量比率（VR） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `VR($close, $volume, 26)` | 通达信 88 |
| `HM:12日容量比率（VR）` | 12日容量比率（VR） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `VR($close, $volume, 12)` | 通达信 88 |
| `HM:26日意愿指标（BR）` | 26日意愿指标（BR） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `BR($open, $close, $high, $low, 26)` | 通达信 88 |
| `HM:14日资金流量指标（MFI）` | 14日资金流量指标（MFI） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `MFI($close, $high, $low, $volume, 14)` | 通达信 88 |
| `HM:9日资金流量指标（MFI）` | 9日资金流量指标（MFI） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `MFI($close, $high, $low, $volume, 9)` | 通达信 88 |
| `HM:意愿指标（BR）` | 意愿指标（BR） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `BR($open, $close, $high, $low, 20)` | https://www.joinquant.com/help/api/help |
| `HM:容量比率（VR）` | 容量比率（VR） | 未能生成测试参考值：测试结果含无穷值 | 表达式能读，但合成测试算出全缺失/含无穷 → 需检查分母保护与预热长度 | `VR($close, $volume, 20)` | https://www.joinquant.com/help/api/help |

## 缺算子（多为模型类）（14 条）

| 因子 | 中文名 | 卡点 | 建议处置 | 原文公式（截断） | 出处 |
|---|---|---|---|---|---|
| `HM:深度学习全频段融合因子` | 深度学习全频段融合因子 | 未登记算子：dl_predict | 深度模型推理：离线算成字段再引用，不补算子 | `GRU/GAN/Transformer 对高频+低频量价端到端挖掘，月度/周度输出信号` | https://stock.finance.sina.com.cn/stock/go.php/vRepo |
| `HM:Score_v5 深度学习因子` | Score_v5 深度学习因子 | 未登记算子：dl_predict | 深度模型推理：离线算成字段再引用，不补算子 | `未见公开公式（深度学习打分模型）` | https://hanming-c.github.io/factor-lit/pdf/券商研报_华源证券 |
| `HM:GAN_GRU 因子` | GAN_GRU 因子 | 未登记算子：dl_predict | 深度模型推理：离线算成字段再引用，不补算子 | `GAN+GRU 合成选股因子` | https://stock.finance.sina.com.cn/stock/go.php/vRepo |
| `HM:VolSDEFactor 符号波动率因子` | VolSDEFactor 符号波动率因子 | 未登记算子：sde_vol, symbolic_regression | `sde_vol, symbolic_regression` 先确认是模型、字段还是真算子 | `符号回归生成公式 + 随机波动率(OU)参数化` | https://arxiv.org/abs/2612.03947 |
| `HM:宏观新闻跳跃风险因子` | 宏观新闻跳跃风险因子 | 未登记算子：fama_macbeth | 横截面回归流程：属验证器/研究流程，不是逐行算子 | `高频跳跃事件 + LLM新闻分类 → 年度再平衡 Fama-MacBeth 因子组合` | https://arxiv.org/abs/2604.13458 |
| `HM:预期特质波动率 Expected IVOL` | 预期特质波动率 Expected IVOL | 未登记算子：expected_component | 一致预期分解：需要分析师预期数据与模型估计 | `已实现IVOL分解为样本外预测分量(expected)+暂时分量` | https://doi.org/10.2139/ssrn.7731819 |
| `HM:债券信号股票因子` | 债券信号股票因子 | 未登记算子：map_to_equity, pca | `map_to_equity, pca` 先确认是模型、字段还是真算子 | `26个债券特征排序组合的共同变动 → 映射至发行人股票` | https://doi.org/10.2139/ssrn.7527218 |
| `HM:行业低自由流通换手因子` | 行业低自由流通换手因子 | 未登记算子：行业成分股按自由流通市值加权的换手率 | `行业成分股按自由流通市值加权的换手率` 先确认是模型、字段还是真算子 | `行业成分股按自由流通市值加权的换手率（取低值方向，中信一级行业层面）` | https://finance.sina.com.cn/stock/stockzmt/2026-12-0 |
| `HM:国泰君安191 Alpha#070` | 国泰君安191 Alpha#070 | 未登记算子：Amount | 字段名写法：应写 `amount` | `Std(Amount(), 6)` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:国泰君安191 Alpha#132` | 国泰君安191 Alpha#132 | 未登记算子：Amount | 字段名写法：应写 `amount` | `Mean(Amount(), 20)` | https://guorn.com/static/upload/file/3/1340654545756 |
| `HM:20日资金流（Money Flow）` | 20日资金流（Money Flow） | 未登记算子：MoneyFlow | 口径待确认（见指标表 needs_confirm） | `MoneyFlow($close, $volume, $vwap, 20)` | https://www.joinquant.com/help/api/help |
| `HM:20日夏普比率` | 20日夏普比率 | 未登记算子：SharpeRatio | 写成 `ts_mean(returns, n) / ts_std(returns, n) * sqrt(252)`（窗口需显式） | `SharpeRatio($close, 20)` | https://www.joinquant.com/help/api/help |
| `HM:60日夏普比率` | 60日夏普比率 | 未登记算子：SharpeRatio | 写成 `ts_mean(returns, n) / ts_std(returns, n) * sqrt(252)`（窗口需显式） | `SharpeRatio($close, 60)` | https://www.joinquant.com/help/api/help |
| `HM:120日夏普比率` | 120日夏普比率 | 未登记算子：SharpeRatio | 写成 `ts_mean(returns, n) / ts_std(returns, n) * sqrt(252)`（窗口需显式） | `SharpeRatio($close, 120)` | https://www.joinquant.com/help/api/help |
