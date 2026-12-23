"""字段契约：表达式里能出现的字段，以及它们的单位、时间轴和阻断条件。

一处定义，三处共用：数据适配层（data.py）、表达式校验（expr.py）、
需求扫描（tools/scan_dictionary.py）。字段口径要改，只改这里。
"""
from __future__ import annotations

FIELD_CONTRACT = {
    "close": {"unit": "元", "axis": "exchange_session", "basis": "复权（默认口径）", "blocked_if": "混用复权与原价、来源未声明"},
    "open": {"unit": "元", "axis": "exchange_session", "basis": "复权（默认口径）", "blocked_if": "混用复权与原价"},
    "high": {"unit": "元", "axis": "exchange_session", "basis": "复权（默认口径）", "blocked_if": "混用复权与原价"},
    "low": {"unit": "元", "axis": "exchange_session", "basis": "复权（默认口径）", "blocked_if": "混用复权与原价"},
    "volume": {"unit": "股", "axis": "exchange_session", "basis": "不复权", "blocked_if": "把手数当股数"},
    "amount": {"unit": "元", "axis": "exchange_session", "basis": "不复权", "blocked_if": "把手数当金额；非正值用于非流动性分母"},
    "returns": {"unit": "小数", "axis": "exchange_session", "basis": "由同一复权基准的收盘价派生", "blocked_if": "自动填充空价、跨股票取昨收"},
    "turn": {"unit": "小数", "axis": "exchange_session", "basis": "供应商换手率，股本口径需注明", "blocked_if": "单位不明；用成交量直接代替换手率"},
    "float_shares": {"unit": "股", "axis": "exchange_session", "basis": "当日已知流通股数", "blocked_if": "用总股本代替，或用最新股本回填历史"},
    "vwap": {"unit": "元", "axis": "exchange_session", "basis": "成交额 / 成交量", "blocked_if": "成交量单位不明"},
    "index_returns": {"unit": "小数", "axis": "exchange_session", "basis": "基准指数收盘价派生", "blocked_if": "基准与个股交易日历不一致"},
    # 市场级（非个股）字段：按 date 对齐后广播到面板，用于剔除风格暴露
    "factor_returns": {"unit": "小数", "axis": "exchange_session", "basis": "多因子收益序列（市场/规模/价值等），须声明是哪一套因子及其构造", "blocked_if": "用单一指数收益冒充多因子；因子定义与构造未声明"},
    "cap": {"unit": "元", "axis": "exchange_session", "basis": "总市值（未复权价 × 总股本）", "blocked_if": "股本口径不明"},
    "equity": {"unit": "元", "axis": "report_period", "basis": "归母净资产", "blocked_if": "用报告期代替公告日"},
    "ta": {"unit": "元", "axis": "report_period", "basis": "总资产", "blocked_if": "用报告期代替公告日"},
    # ── PIT 财务字段：必须经 attach_pit_financials 按公告日挂载，禁止用报告期直接对齐 ──
    "np_ttm": {"unit": "元", "axis": "report_period", "basis": "归母净利润 TTM", "blocked_if": "报告期代替公告日"},
    "rev_ttm": {"unit": "元", "axis": "report_period", "basis": "营业收入 TTM", "blocked_if": "报告期代替公告日"},
    "cogs_ttm": {"unit": "元", "axis": "report_period", "basis": "营业成本 TTM", "blocked_if": "报告期代替公告日"},
    "cfo_ttm": {"unit": "元", "axis": "report_period", "basis": "经营现金流 TTM", "blocked_if": "报告期代替公告日"},
    "rd_ttm": {"unit": "元", "axis": "report_period", "basis": "研发支出 TTM", "blocked_if": "报告期代替公告日"},
    "dividend_12m": {"unit": "元/股", "axis": "report_period", "basis": "近 12 个月每股分红（含税）", "blocked_if": "未做除权调整"},
    "total_liab": {"unit": "元", "axis": "report_period", "basis": "总负债", "blocked_if": "报告期代替公告日"},
    "np_q": {"unit": "元", "axis": "report_period", "basis": "单季归母净利润", "blocked_if": "用累计值当单季"},
    "rev_q": {"unit": "元", "axis": "report_period", "basis": "单季营业收入", "blocked_if": "用累计值当单季"},
    "gp_q": {"unit": "元", "axis": "report_period", "basis": "单季毛利", "blocked_if": "用累计值当单季"},
    "roe_q": {"unit": "小数", "axis": "report_period", "basis": "单季 ROE（归母）", "blocked_if": "年化口径未声明"},
    "np_yoy": {"unit": "小数", "axis": "report_period", "basis": "单季净利润同比", "blocked_if": "与上一年同季未对齐"},
    "eps_fy1": {"unit": "元/股", "axis": "report_period", "basis": "一致预期未来 12 个月 EPS", "blocked_if": "预期快照日期不明"},
    "eps_est": {"unit": "元/股", "axis": "report_period", "basis": "分析师 EPS 预测截面", "blocked_if": "预测快照日期不明"},
    "consensus_np_q": {"unit": "元", "axis": "report_period", "basis": "单季净利润一致预期", "blocked_if": "预期快照日期不明"},
    "surprise": {"unit": "元", "axis": "report_period", "basis": "历史盈利超预期序列", "blocked_if": "用当期实际值反推"},
    "n_up": {"unit": "个", "axis": "exchange_session", "basis": "近 N 日上调评级家数", "blocked_if": "评级变动日期不明"},
    "n_down": {"unit": "个", "axis": "exchange_session", "basis": "近 N 日下调评级家数", "blocked_if": "评级变动日期不明"},
    "n_cover": {"unit": "个", "axis": "exchange_session", "basis": "覆盖分析师家数", "blocked_if": "快照日期不明"},
    "target_price": {"unit": "元", "axis": "exchange_session", "basis": "分析师目标价", "blocked_if": "快照日期不明"},
    "net_issuance": {"unit": "元", "axis": "exchange_session", "basis": "净股票发行额（全市场口径）", "blocked_if": "口径未声明"},
    "holders": {"unit": "户", "axis": "report_period", "basis": "股东户数", "blocked_if": "公告日未对齐"},
    "pledged_shares": {"unit": "股", "axis": "report_period", "basis": "质押股数", "blocked_if": "公告日未对齐"},
    "held_shares": {"unit": "股", "axis": "report_period", "basis": "被质押标的持股", "blocked_if": "公告日未对齐"},
    "fund_hold_mv": {"unit": "元", "axis": "exchange_session", "basis": "公募基金持仓市值", "blocked_if": "报告期未对齐"},
    "free_float_cap": {"unit": "元", "axis": "exchange_session", "basis": "自由流通市值", "blocked_if": "股本口径不明"},
    "dividend": {"unit": "元/股", "axis": "report_period", "basis": "每股分红（事件序列）", "blocked_if": "除权日未对齐"},
    "industry": {"unit": "分类", "axis": "exchange_session", "basis": "行业分类（申万或其他，须注明）", "blocked_if": "分类标准与层级不明"},
}

# Explicit upstream columns: no forward fill, imputation or model inference.
for _base, _lags in {'holders': [1], 'fund_hold_mv':[1], 'free_float_cap':[1],
                    'rev_q':[4], 'np_q':[4], 'gp_q':[4], 'roe_q':[4], 'np_yoy':[1]}.items():
    for _lag in _lags:
        FIELD_CONTRACT[f'{_base}_report_lag{_lag}'] = dict(FIELD_CONTRACT[_base],
            basis=f'{_base} 前 {_lag} 个可比报告期的历史值，按当时披露版本提供',
            blocked_if='缺期、修订回填或披露时间不明')
for _base in ('equity','ta'):
    FIELD_CONTRACT[_base+'_period_start'] = dict(FIELD_CONTRACT[_base],basis='与分子同一计量期的期初值：'+_base)
for _tag in ('capacity_cycle','demand_structure'):
    FIELD_CONTRACT['text_'+_tag] = dict(unit='数值标签',axis='exchange_session',basis='研报标签 '+_tag,
        blocked_if='未注明模型版本、编码、报告发布时间或样本归属')
for _k in range(1,65):
    for _prefix, _basis in [('w','当期已知权重'), ('f','对应的分项因子值')]:
        FIELD_CONTRACT[f'{_prefix}_{_k}'] = dict(unit='按分项声明',axis='exchange_session',basis=f'{_basis} {_k}',
            blocked_if='权重来源、特征定义或可用时点不明确')

FIELD_CONTRACT['peer_cash_profit_25'] = dict(unit='25个比值',axis='report_period',
    basis='逐公司给出原文25家同行的 (cfo_ttm+rd_ttm)/ta 向量',blocked_if='同行不足或使用行业替代')
for _i in range(3):
    FIELD_CONTRACT[f'dividend_events_y{_i}'] = dict(unit='次',axis='report_period',
        basis=f'最近已实施年度向前 {_i} 年的现金分红事件数',blocked_if='缺年以零填充')

KNOWN_FIELDS = tuple(FIELD_CONTRACT)


def known(name: str) -> bool:
    return name in FIELD_CONTRACT
