"""Locate and load the pinned AgentMatrix research checkout.

The upstream repository is a git submodule at ``upstream/agentmatrix-research``
so that the operator library and the validator under test are exactly the
versions recorded in ``upstream/LOCK.json``.  Nothing here writes to it.
"""
from __future__ import annotations

import functools
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_SUBMODULE = "upstream/agentmatrix-research"
ENV_VAR = "FACTOR_OPS_UPSTREAM"

#: Demo panel shape used by ``scripts/ci_factor_validate.py`` upstream.
DEMO_PERIODS = 320
DEMO_CODES = 8
DEMO_SEED = 42


class UpstreamNotAvailable(RuntimeError):
    """The pinned checkout is missing or cannot be imported."""


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def locate() -> Path:
    """Return the upstream checkout root, or raise with the reason."""
    raw = os.environ.get(ENV_VAR) or str(repo_root() / DEFAULT_SUBMODULE)
    root = Path(raw).expanduser().resolve()
    if not (root / "research_core" / "factor_lab" / "formula_compiler.py").is_file():
        raise UpstreamNotAvailable(
            f"找不到上游 checkout：{root}\n"
            f"请先在仓库根执行 git submodule update --init --depth 1，"
            f"或用 {ENV_VAR} 指向已检出的 agentmatrix-research。"
        )
    return root


def commit() -> str:
    """Resolved commit of the upstream checkout ('' when git is unavailable)."""
    root = locate()
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True,
        )
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def lock() -> dict:
    path = repo_root() / "upstream" / "LOCK.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


@functools.lru_cache(maxsize=1)
def _load():
    root = locate()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from research_core.factor_lab import formula_compiler as fc  # noqa: PLC0415
    from research_core.factor_lab import operators as ops  # noqa: PLC0415
    return fc, ops


def formula_compiler():
    """Upstream ``formula_compiler`` module (tokenizer, parser, compile_formula)."""
    return _load()[0]


def operators():
    """Upstream operator library module."""
    return _load()[1]


def compile_formula(formula: str, field_map: dict | None = None, alpha_name: str = "_alpha"):
    """Compile with the *upstream* compiler so the vocabulary is theirs, not ours."""
    return formula_compiler().compile_formula(formula, field_map=field_map, alpha_name=alpha_name)


def show_source(formula: str, field_map: dict | None = None) -> str:
    return formula_compiler().compile_and_show(formula, field_map=field_map)


def demo_panel() -> pd.DataFrame:
    """Rebuild the exact panel ``ci_factor_validate.validate_submission`` makes.

    Same period count, code count and seed, so a value computed here is
    comparable with the value the upstream validator produces.
    """
    rng = np.random.default_rng(DEMO_SEED)
    dates = pd.date_range("2021-01-01", periods=DEMO_PERIODS, freq="B")
    codes = [f"stock_{idx:03d}" for idx in range(1, DEMO_CODES + 1)]

    records = []
    for code_idx, code in enumerate(codes):
        close = 12 + code_idx * 2.5
        float_shares = 8.0e8 + 1.0e8 * code_idx
        for date in dates:
            shock = rng.normal(0.0006 * (code_idx + 1), 0.015)
            close = max(close * (1 + shock), 1.0)
            volume = int(rng.integers(500_000, 5_000_000))
            records.append({
                "date": date, "code": code,
                "open": max(close * (1 + rng.normal(0, 0.004)), 0.5),
                "high": max(close * (1 + abs(rng.normal(0, 0.01))), close),
                "low": min(close * (1 - abs(rng.normal(0, 0.01))), close),
                "close": close,
                "volume": volume,
                "amount": int(rng.integers(5_000_000, 50_000_000)),
                "float_shares": float_shares,
                "turnover_rate": round(volume / float_shares, 8),
            })

    panel = pd.DataFrame(records)
    ordered = panel.sort_values(["code", "date"], kind="mergesort")
    panel["returns"] = ordered.groupby("code", sort=False)["close"].pct_change().reindex(panel.index)
    panel["vwap"] = panel["amount"] / panel["volume"].replace(0, np.nan)
    index_close = panel.groupby("date")["close"].mean().sort_index()
    panel["index_returns"] = panel["date"].map(index_close.pct_change())
    return panel


def demo_columns() -> set[str]:
    """Columns the upstream demo panel really carries."""
    return {
        "date", "code", "open", "high", "low", "close", "volume", "amount",
        "float_shares", "turnover_rate", "returns", "vwap", "index_returns",
    }


#: 上游没有、由我们补的算子：名字 → 探测公式（真的编译并调用一次才算“有”）。
EXTENSION_PROBES: dict[str, str] = {
    "ZSCORE": "ZSCORE(CLOSE)",
    "WINSORIZE": "WINSORIZE(CLOSE)",
    "TS_MEDIAN": "TS_MEDIAN(CLOSE, 5)",
    "TS_COUNT": "TS_COUNT(CLOSE, 5)",
    "TS_PRODUCT": "TS_PRODUCT(CLOSE, 5)",
    "MAX2": "MAX2(CLOSE, OPEN)",
    "MIN2": "MIN2(CLOSE, OPEN)",
    "GROUP_MEAN": "GROUP_MEAN(CLOSE, INDUSTRY)",
    "GROUP_MEDIAN": "GROUP_MEDIAN(CLOSE, INDUSTRY)",
    "GROUP_RANK": "GROUP_RANK(CLOSE, INDUSTRY)",
    "REGRESID": "REGRESID(CLOSE, OPEN, 5)",
    "RESIDUAL_STD": "RESIDUAL_STD(CLOSE, OPEN, 5)",
    "MULTIRESID": "MULTIRESID(CLOSE, VECTORS, 5)",
    "VECTOR_STD": "VECTOR_STD(VECTORS)",
    "VECTOR_MEAN": "VECTOR_MEAN(VECTORS)",
    "VECMEDIAN25": "VECMEDIAN25(PEERS25)",
}


def probe_panel() -> pd.DataFrame:
    """给能力探测用的小面板：含分组列与向量列，窗口 5 能满窗。"""
    dates = pd.date_range("2021-01-01", periods=12, freq="B")
    records = []
    for index, code in enumerate(["a", "b"]):
        for step, date in enumerate(dates):
            close = 10.0 + index + 0.1 * step
            records.append({
                "date": date, "code": code, "open": close - 0.1,
                "high": close + 0.2, "low": close - 0.2, "close": close,
                "volume": 1_000 + step, "amount": (1_000 + step) * close,
                "industry": "I" + str(index), "float_shares": 1.0e9,
                "turnover_rate": 0.01,
                "vectors": [float(step + j) for j in range(3)],
                "peers25": [float(step + j) for j in range(25)],
            })
    return pd.DataFrame(records)


@functools.lru_cache(maxsize=1)
def capabilities() -> dict:
    """逐条探测扩展算子：真的编译 + 真的在探测面板上算一次。

    探测失败（没打补丁的上游）就把该名字记为不可用，编译器据此报缺口，绝不假装支持。
    """
    available: dict[str, bool] = {}
    panel = probe_panel()
    for name, formula in EXTENSION_PROBES.items():
        try:
            function = compile_formula(formula, alpha_name="_probe")
            function(panel)
            available[name] = True
        except Exception:
            available[name] = False
    return {
        "extension": available,
        "extended": sorted(name for name, ok in available.items() if ok),
        "base": ["INDNEUTRALIZE"],
    }


def status() -> dict:
    """Facts about the environment, for reports and the CLI banner."""
    payload = {"available": False, "root": "", "commit": "", "locked": lock()}
    try:
        payload["root"] = str(locate())
        payload["commit"] = commit()
        payload["available"] = True
        fc = formula_compiler()
        payload["operators"] = sorted(fc._PANEL_OPERATORS) + sorted(fc._SERIES_OPERATORS) + sorted(fc._WIDE_OPERATORS)
        payload["extension"] = capabilities()["extension"]
    except UpstreamNotAvailable as exc:
        payload["reason"] = str(exc)
    return payload
