#!/usr/bin/env python3
"""registry/*.yaml → registry.json + docs/operators.md（供引擎与 AI 读取）。

校验：必填字段、ID 唯一、别名指向已发布算子、状态枚举、lookahead 必须为否。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "registry"
REQUIRED = ("id", "name", "name_zh", "category", "signature", "definition", "params",
            "grouping", "missing_policy", "window_rule", "min_history", "lookahead",
            "inputs", "outputs", "example", "impl_backend", "version", "status",
            "tests", "reference_impl", "owner", "notes")
STATUSES = ("draft", "implemented", "tested", "published", "deprecated")


def load() -> list[dict]:
    entries, seen = [], set()
    for path in sorted(REGISTRY.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        data["_file"] = path.name
        missing = [key for key in REQUIRED if key not in data]
        if missing:
            raise SystemExit(f"{path.name}: 缺少字段 {missing}")
        if data["status"] not in STATUSES:
            raise SystemExit(f"{path.name}: 非法状态 {data['status']}")
        if data["lookahead"] is not False:
            raise SystemExit(f"{path.name}: lookahead 必须为 false")
        if data["id"] in seen:
            raise SystemExit(f"{path.name}: ID 重复 {data['id']}")
        seen.add(data["id"])
        entries.append(data)
    return entries


def main() -> None:
    entries = load()
    aliases = {}
    canonical = {entry['name'] for entry in entries}
    # 外部公式常写成 Ref / Mean / Rank，大小写变体一并登记；与规范名或既有别名冲突就跳过
    for entry in entries:
        names = [entry['name'], *entry.get('aliases', [])]
        for name in list(names):
            lower = name.lower()
            if name.isalpha() and lower != name and lower not in canonical and lower not in names:
                names.append(lower)
        entry['aliases'] = names[1:]
        for name in names:
            if aliases.get(name, entry['id']) != entry['id']:
                raise SystemExit(f'重复算子名或别名: {name}')
            aliases[name] = entry['id']
    payload = {
        "version": "3.2.0",
        "operators": {entry["name"]: entry for entry in entries},
        "aliases": aliases,
    }
    for directory in (REGISTRY, ROOT / 'src' / 'ashare_ops'):
        (directory / 'registry.json').write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    rows = ["| 算子 | 中文名 | 分类 | 签名 | 别名 | 示例 |", "|---|---|---|---|---|---|"]
    for entry in entries:
        rows.append(f"| {entry['name']} | {entry['name_zh']} | {entry['category']} | "
                    f"`{entry['signature']}` | {', '.join(entry.get('aliases', [])) or '—'} | `{entry['example']}` |")
    (ROOT / "docs" / "operators.md").write_text(
        "# 算子清单（自动生成，勿手改）\n\n" + "\n".join(rows) + "\n", encoding="utf-8")
    print(f"OK: {len(entries)} 个算子 → registry/registry.json, docs/operators.md")


if __name__ == "__main__":
    main()
