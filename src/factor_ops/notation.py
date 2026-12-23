"""按行业通行口径给「我们读不了」的写法分类。

为什么需要它：我们过去把这些情况一律叫「写法不符合表达式语法」，听起来像"我们库写错了"。
但对照主流平台（Qlib / WorldQuant BRAIN / Alpha101）会发现，这些情况在行业里各有明确的处置方式：

| 我们的内部状态 | 行业口径 | 行业处置 |
|---|---|---|
| 记法差异（单位、参数名） | 表达式语言里没有这种写法 ≠ 不合法 | **转写成标准记法**（`ts_sum(x, 756)`） |
| 未知算子名 | Qlib 官方：`ExpressionSyntaxError`（未知算子名） | **注册自定义算子**（`qlib.init(custom_ops=[...])`）后才可用 |
| 模型/文本输出当算子用 | 两个平台都不在表达式层做模型推理 | **离线算好落成字段**，表达式只做统计变换（`group_mean($text_score, industry)`） |
| 多因子加权和 | 复合因子，不是单因子 | Qlib 用多列 feature 组合，**权重必须显式** |
| 缺窗口 / 缺权重 / 分组定义不清 | 各平台同样要求显式 | **补全定义**（不许猜） |

本模块只做分类与"标准写法长什么样"的对照，不替因子改写（改写要回原文、要留依据）。
"""
from __future__ import annotations

import re
from typing import NamedTuple

# 行业口径的类别（标签只用这些词，不再自创）
CATEGORY_NOTATION = "记法差异·可转写"
CATEGORY_UNREGISTERED_OP = "未注册算子"
CATEGORY_OFFLINE_FIELD = "模型/文本输出·应离线落成字段"
CATEGORY_COMPOSITE = "复合因子·权重需显式"
CATEGORY_NON_EXPRESSION = "非闭式表达式·需注册算子或落字段"
CATEGORY_INCOMPLETE = "定义不全·窗口或分组需显式"
CATEGORY_UNREGISTERED_FIELD = "未注册字段·需提供该字段"

CATEGORY_SOURCE = {
    CATEGORY_NOTATION: "两个平台一致：表达式语言只认自己的记法，等价写法要转写",
    CATEGORY_UNREGISTERED_OP: "Qlib 官方术语：未知算子名会抛 ExpressionSyntaxError，解法是注册自定义算子",
    CATEGORY_OFFLINE_FIELD: "行业通行：模型/文本先离线算成字段，表达式层只做算术与统计",
    CATEGORY_COMPOSITE: "Qlib 用多列 feature（DataLoader）组合，权重必须显式写出",
    CATEGORY_NON_EXPRESSION: "Qlib 只内置单变量 Resi(y, x)；多变量回归要注册自定义算子",
    CATEGORY_INCOMPLETE: "Qlib / BRAIN 同样要求窗口与分组显式，没有隐含默认",
    CATEGORY_UNREGISTERED_FIELD: "Qlib 表达式只接受已登记字段（$field / 点时 $$field），未知字段与未知算子同样报 ExpressionSyntaxError",
}

# 模型 / 文本类算子名（出现即说明"该落成字段"，而不是"该补算子"）
MODEL_OPS = {
    "dl_predict", "pca", "fama_macbeth", "llm_tag", "sde_vol", "symbolic_regression",
    "map_to_equity", "expected_component", "gru", "transformer", "seq2seq", "word2vec",
    "text_score", "llm_score",
}


class Classification(NamedTuple):  # noqa: D101 - 见 docstring
    category: str          # 行业口径类别
    standard_form: str     # 标准写法（BRAIN / Qlib 记法）或应做什么
    source: str            # 这个判断的依据来自哪家


_RULES: list[tuple[re.Pattern[str], str, str]] = [
    # 时间单位写法：3y / 6m / 20d
    (re.compile(r"\b\d+\s*[ymd]\b", re.I), CATEGORY_NOTATION,
     "把时间单位写成显式窗口天数：`ts_sum(dividend_flag, 756) / 3`（3 年 ≈ 756 个交易日）"
     "；BRAIN 同写法 `ts_sum(cond, 756)`，Qlib 写作 `Sum($cond, 756)`"),
    # 报告期滞后
    (re.compile(r"report\s*=", re.I), CATEGORY_NOTATION,
     "行业两种标准写法：① 把财报字段做成「按公告日可见的日频面板」（Qlib 的 `$$field` 点时字段），"
     "之后直接用 `delay(x, 1)`；② 注册报告期轴算子 `delay_q(x, 1)`。"
     "BRAIN 无报告期轴算子，同样靠第一种做法"),
    # 分组键参数名
    (re.compile(r"peers\s*=", re.I), CATEGORY_NOTATION,
     "分组键写成显式分组名：`group_median(x, peers)`（BRAIN）/ 我们写作 `industry_median(x, industry)`；"
     "关键是 peers 的定义要写清（25 家美国同行 ≠ 申万行业）"),
    # 回归式
    (re.compile(r"~"), CATEGORY_NON_EXPRESSION,
     "回归设定要显式化：单变量可用 `Resi(y, x, d)`（Qlib）；多变量要注册自定义算子，"
     "或离线把残差算成字段后引用"),
    # 复合因子求和
    (re.compile(r"sum\s*\(\s*k\s*=", re.I), CATEGORY_COMPOSITE,
     "展开成显式加权和并写清权重：`w1*f1 + w2*f2 + ...`（Qlib 用多列 feature 组合，BRAIN 直接写加权和）"),
    # 字符串/标签参数（文本类）
    (re.compile(r"\"[^\"]+\"\s*\)"), CATEGORY_OFFLINE_FIELD,
     "文本/模型先离线算成字段，再在表达式里做统计变换：`group_mean(text_capacity_cycle, industry)`"),
]

_MODEL_OP_RE = re.compile(r"\b(" + "|".join(sorted(MODEL_OPS)) + r")\s*\(")


def classify(expression: str, unknown_ops: list[str] | None = None) -> Classification:
    """给一条读不了的表达式定性（行业口径）。

    unknown_ops：编译器解析出的未知算子名；若其中含模型/文本算子，按"应落成字段"处理。
    """
    text = (expression or "").strip()
    unknown = list(unknown_ops or [])

    model_hits = [op for op in unknown if op in MODEL_OPS]
    if model_hits or _MODEL_OP_RE.search(text):
        names = ", ".join(model_hits or [m.group(1) for m in _MODEL_OP_RE.finditer(text)])
        return Classification(
            CATEGORY_OFFLINE_FIELD,
            f"先把 `{names}` 离线算出并落成字段，表达式里只引用该字段做统计变换"
            f"（例：`group_mean(dl_score_v5, industry)`）——补算子解决不了它",
            CATEGORY_SOURCE[CATEGORY_OFFLINE_FIELD],
        )

    for pattern, category, standard in _RULES:
        if pattern.search(text):
            return Classification(category, standard, CATEGORY_SOURCE[category])

    if unknown:
        return Classification(
            CATEGORY_UNREGISTERED_OP,
            f"注册自定义算子后即可用（Qlib：`qlib.init(custom_ops=[...])`）：{', '.join(unknown)}",
            CATEGORY_SOURCE[CATEGORY_UNREGISTERED_OP],
        )

    return Classification(
        CATEGORY_INCOMPLETE,
        "表达式语法本身不合法，且看不出属于上述哪类——需要人工看原式",
        "需要人工判断",
    )


def demo() -> None:  # pragma: no cover - 供人工快速查看
    samples = [
        ("HM:DIV_STABILITY", "count(dividend, 3y) / 3"),
        ("HM:SHARECOUNT_CHANGE", "holders / delay(holders, report=1) - 1"),
        ("HM:PR-CP", "industry_median((cfo_ttm + rd_ttm) / ta, peers=25)"),
        ("HM:情绪残差", "resid(sentiment ~ 415 个公司特征)"),
        ("HM:综合量价", "sum(k=1..16, w_k * f_k)"),
        ("HM:文本因子", 'industry_mean(llm_tag(report_text, "capacity_cycle"), industry)'),
        ("HM:深度学习", "dl_predict(model=score_v5, features=[price_volume])"),
    ]
    for fid, expr in samples:
        result = classify(expr)
        print(f"{fid:22} {result.category:24} {result.standard_form[:70]}")


if __name__ == "__main__":  # pragma: no cover
    demo()
