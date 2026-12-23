#!/usr/bin/env python3
"""技术指标 → 基础算子表达式：展开、实跑、出报告。

    python3 tools/indicator_expand.py [--json reports/indicator_expansion.json]
                                      [--report docs/indicators.md]
                                      [--demand reports/operator_demand.json]

指标的表达式只由已登记算子拼出（`indicators/indicators.json`）；本工具做三件事：
  1. 把 `{参数}` 与 `where` 里的中间量逐层代换，得到一条可直接求值的表达式；
  2. 在确定性合成面板（含 open/high/low/close/volume）上真跑一遍，非空才算展开成功；
  3. 与 `demand_scan` 的缺口清单对照，看字典里那些指标名铺到了什么程度。
合成数据只用来验证「式子算得出来、形状对」，不代表任何投资含义。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import ashare_ops as ops  # noqa: E402

TABLE = ROOT / "indicators" / "indicators.json"
FIELDS = ("open", "high", "low", "close", "volume")


def panel(periods: int = 320, codes: int = 4, seed: int = 42) -> pd.DataFrame:
    """确定性合成面板：用随机游走造合理的 OHLC，不引用任何真实行情。"""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2022-01-03", periods=periods)
    frames = []
    for index in range(codes):
        steps = rng.normal(0.0, 0.02, periods)
        close = 10.0 * np.exp(np.cumsum(steps))
        spread = np.abs(rng.normal(0.0, 0.01, periods)) + 0.004
        high = close * (1 + spread)
        low = close * (1 - spread)
        open_ = np.concatenate([[close[0]], close[:-1]]) * (1 + rng.normal(0, 0.004, periods))
        open_ = np.clip(open_, low, high)
        frames.append(pd.DataFrame({
            "date": dates,
            "code": f"C{index}",
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": rng.uniform(1e6, 5e6, periods),
            "vwap": (high + low + close) / 3,
        }))
    return pd.concat(frames, ignore_index=True)


def render(entry: dict) -> str:
    """把 where 里的中间量逐层代换，再代入参数。"""
    text = entry["expr"]
    bounds = dict(entry.get("where") or {})
    for _ in range(8):
        changed = False
        for key in sorted(bounds, key=len, reverse=True):
            pattern = r"\b" + re.escape(key) + r"\b"
            if re.search(pattern, text):
                text = re.sub(pattern, "(" + bounds[key] + ")", text)
                changed = True
        if not changed:
            break
    else:
        raise ValueError("中间量代换没有收敛：" + entry["expr"])
    return text.format(**entry.get("params", {}))


def expand() -> dict:
    table = {name: value for name, value in json.loads(TABLE.read_text(encoding="utf-8")).items()
             if not name.startswith("_")}
    data = panel()
    rows = []
    for name, entry in table.items():
        row = {"name": name, "name_zh": entry.get("name_zh", ""), "family": entry.get("family", ""),
               "params": entry.get("params", {}), "note": entry.get("note", "")}
        try:
            expression = render(entry)
        except (KeyError, ValueError) as error:
            row.update(expression="", status="render_failed", reason=f"{type(error).__name__}: {error}")
            rows.append(row)
            continue
        row["expression"] = expression
        info = ops.analyze(expression)
        row["functions"] = sorted(set(info.functions))
        row["fields"] = sorted(set(info.fields))
        if info.error:
            row.update(status="analyze_failed", reason=info.error)
            rows.append(row)
            continue
        missing = [field for field in row["fields"] if field not in data.columns]
        if missing:
            row.update(status="needs_field", reason="合成面板缺列：" + ", ".join(missing))
            rows.append(row)
            continue
        try:
            values = ops.compute(data, expression)
        except Exception as error:  # noqa: BLE001 展开失败也要留档，不能静默跳过
            row.update(status="evaluate_failed", reason=f"{type(error).__name__}: {error}")
            rows.append(row)
            continue
        valid = int(np.isfinite(values).sum())
        row.update(status="ok" if valid else "always_missing", valid=valid, rows=len(values))
        rows.append(row)
    status = {name: sum(1 for row in rows if row["status"] == name)
              for name in sorted({row["status"] for row in rows})}
    return {"panel": {"rows": len(data), "periods": 320, "codes": 4, "seed": 42},
            "counts": status, "indicators": rows}


def compare_with_demand(report: dict, demand: Path | None) -> dict:
    """字典里的技术指标名 vs 本表已铺开的指标名。"""
    if not demand or not demand.is_file():
        return {}
    data = json.loads(demand.read_text(encoding="utf-8"))
    technical = (data.get("buckets", {}).get("technical", {}) or {}).get("detail", {})
    covered = {row["name"] for row in report["indicators"]}
    return {
        "dictionary_technical_names": len(technical),
        "dictionary_technical_factors": len(set().union(*technical.values())) if technical else 0,
        "expanded_names": sorted(covered & set(technical)),
        "still_open": {name: fids for name, fids in technical.items() if name not in covered},
    }


TITLES = {"ok": "展开并在合成面板算出值", "always_missing": "整列缺失", "needs_field": "缺面板字段",
          "analyze_failed": "表达式无法解析", "evaluate_failed": "求值报错", "render_failed": "中间量代换失败"}


def markdown(report: dict, demand: Path | None) -> str:
    rows = report["indicators"]
    lines = [
        "# 技术指标 → 基础算子展开（自动生成）",
        "",
        f"共 {len(rows)} 个指标定义，面板 {report['panel']['rows']} 行"
        f"（{report['panel']['periods']} 个交易日 × {report['panel']['codes']} 只，固定种子 "
        f"{report['panel']['seed']}，合成数据）。",
        "",
        "状态：" + "；".join(f"{TITLES.get(k, k)} {v}" for k, v in report["counts"].items()),
        "",
        "展开成功只说明「用现有算子能写出这个指标并在面板上算出值」，不代表指标有效。",
        "",
        "| 指标 | 中文名 | 家族 | 参数 | 展开表达式 | 状态 | 面板有效行 |",
        "|---|---|---|---|---|---|---:|",
    ]
    for row in rows:
        params = ", ".join(f"{k}={v}" for k, v in row["params"].items()) or "—"
        lines.append(f"| `{row['name']}` | {row['name_zh']} | {row['family']} | {params} | "
                     f"`{row['expression']}` | {TITLES.get(row['status'], row['status'])} | "
                     f"{row.get('valid', '—')} |")
    compare = compare_with_demand(report, demand)
    if compare:
        lines += ["", "## 与字典缺口清单对照", "",
                  f"字典里归为技术指标的名字 {compare['dictionary_technical_names']} 个、"
                  f"涉及 {compare['dictionary_technical_factors']} 条因子；"
                  f"本表已铺开 {len(compare['expanded_names'])} 个。", "",
                  "**已铺开**：" + "、".join(f"`{n}`" for n in compare["expanded_names"]),
                  "", "**还没铺开**：" + "、".join(f"`{n}`（{len(f)} 条）" for n, f in
                                                   sorted(compare["still_open"].items(),
                                                          key=lambda kv: (-len(kv[1]), kv[0])))]
    for row in rows:
        if row.get("note"):
            lines += ["", f"> `{row['name']}`：{row['note']}"]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--demand", type=Path, default=ROOT / "reports" / "operator_demand.json")
    args = parser.parse_args()
    report = expand()
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.report:
        args.report.write_text(markdown(report, args.demand), encoding="utf-8")
    print(f"indicators={len(report['indicators'])} " +
          " ".join(f"{k}={v}" for k, v in report["counts"].items()))
    for row in report["indicators"]:
        if row["status"] != "ok":
            print(f"  {row['status']:16s} {row['name']:14s} {row.get('reason', '')[:80]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
