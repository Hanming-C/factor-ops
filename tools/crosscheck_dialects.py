#!/usr/bin/env python3
"""拿老师验证器的 formula_compiler 当第二套实现，和我们的表达式逐点对拍。

用法：
    python3 tools/crosscheck_dialects.py --repo ~/Desktop/agentmatrix-research \
        --panel data/csi300_ohlc.parquet --benchmark data/csi300_index_daily.parquet \
        --out docs/dialect_matrix.csv [--register-delay]

--register-delay：在内存里给他们的 _PANEL_OPERATORS 补一行 DELAY（不改他的仓库），
用来验证「补一行就能吃下我们大多数表达式」这个结论。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

CASES = {
    "VOL_20": "ts_std(returns, 20) * sqrt(252)",
    "VOL_60": "ts_std(returns, 60) * sqrt(252)",
    "MAXRET_20": "ts_max(returns, 20)",
    "AMPLITUDE_20": "ts_mean((high - low) / delay(close, 1), 20)",
    "AMIHUD_20": "ts_mean(abs(returns) / amount, 20)",
    "TURNOVER_20": "ts_mean(turn, 20)",
    "TURNOVER_CHANGE": "ts_mean(turn, 20) / ts_mean(turn, 252) - 1",
    "SHADOW_RATIO_20": "ts_mean((close - low) / max(high - low, 1e-8), 20)",
    "INTRADAY_REV_20": "-ts_mean(close / open - 1, 20)",
    "NRET_20": "ts_mean(open / delay(close, 1) - 1, 20)",
    "REV_1M": "-(close / delay(close, 21) - 1)",
    "MOM_12_1": "delay(close, 21) / delay(close, 252) - 1",
    "BETA_252": "ols_slope(returns, index_returns, 252)",
    "IVOL_60_MKT": "resid_std(returns, index_returns, 60) * sqrt(252)",
    "KPLUS_20": "ts_mean((2 * close - high - low) / delay(close, 1) - (open / delay(close, 1) - 1), 20)",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--panel", required=True)
    parser.add_argument("--benchmark", default=None)
    parser.add_argument("--codes", type=int, default=40)
    parser.add_argument("--out", default="docs/dialect_matrix.csv")
    parser.add_argument("--register-delay", action="store_true")
    args = parser.parse_args()

    sys.path.insert(0, str(Path(args.repo).expanduser()))
    from research_core.factor_lab import formula_compiler as fc

    if args.register_delay:
        fc._PANEL_OPERATORS["DELAY"] = ("ts_delay", 1)

    from factor_ops import dialects, load_panel
    from factor_ops.expr import evaluate

    context = load_panel(args.panel, args.benchmark)
    panel = context.panel.copy()
    keep = sorted(panel["code"].unique())[: args.codes]
    panel = panel[panel["code"].isin(keep)].copy()
    if "total_turnover" in panel.columns:
        panel["amount"] = panel["total_turnover"]
    panel["vwap"] = panel["amount"] / panel["volume"].replace(0, np.nan)
    panel["index_returns"] = context.series("index_returns").reindex(panel.index).to_numpy()
    ordered = panel.sort_values(["code", "date"]).reset_index(drop=True)

    subset = panel.reset_index(drop=True)
    subset_context = type(context)(subset)

    rows = []
    for name, expression in CASES.items():
        translated, reason = dialects.to_gtja(expression)
        if translated is None:
            rows.append({"factor": name, "verdict": "方言缺失", "detail": reason})
            continue
        try:
            function = fc.compile_formula(translated, field_map=dialects.FIELD_MAP, alpha_name="f")
            theirs = np.asarray(function(ordered), dtype="float64")
        except Exception as error:  # noqa: BLE001
            rows.append({"factor": name, "verdict": "编译/运行失败",
                         "detail": f"{type(error).__name__}: {error}"[:110]})
            continue

        mine = evaluate(expression, subset_context)
        left = pd.DataFrame({"date": subset["date"], "code": subset["code"],
                             "mine": mine.to_numpy(dtype="float64")})
        right = pd.DataFrame({"date": ordered["date"], "code": ordered["code"], "theirs": theirs})
        pair = left.merge(right, on=["date", "code"])[["mine", "theirs"]].dropna()
        if pair.empty:
            rows.append({"factor": name, "verdict": "无重叠样本", "detail": translated})
            continue
        deviation = (pair["mine"] - pair["theirs"]).abs()
        same = int((deviation <= 1e-9 + 1e-9 * pair["theirs"].abs()).mean() * 100)
        rows.append({"factor": name, "verdict": "数值一致" if same > 99 else "数值不一致",
                     "detail": f"一致率 {same}% · 最大绝对偏差 {float(deviation.max()):.2e} · 译式 {translated}"[:160]})

    frame = pd.DataFrame(rows)
    print(frame.to_string(index=False))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.out, index=False, encoding="utf-8-sig")
    counts = frame["verdict"].value_counts().to_dict()
    print("\n", counts, "→", args.out)


if __name__ == "__main__":
    main()
