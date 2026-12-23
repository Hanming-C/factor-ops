# 算子字典构建

从仓库根运行。公式在 `tools/operator_formulas.json`，档案取自独立包，源码通过 inspect 提取。每次构建会运行合成样本，逐点结果须来自同一次锁定的临时副本，不使用旧版摘要。

```bash
set -eo pipefail
D=$(mktemp -d "${TMPDIR:?}/ops-web.XXXXXX")
npm install --ignore-scripts --prefix "$D" mathjax-full@3.2.2
UP=upstream/agentmatrix-research
mkdir "$D/up"
git -C "$UP" archive HEAD | tar -x -C "$D/up"
git -C "$D/up" apply "$PWD/integrations/agentmatrix/agentmatrix-operators.patch"
FACTOR_OPS_UPSTREAM="$D/up" python3 tools/operator_parity.py --json > "$D/parity.json"
NODE_PATH="$D/node_modules" python3 tools/operator_dictionary.py --parity "$D/parity.json" --out "$HOME/Desktop/quant_research/site/operators/index.html"
```

站点打包脚本把生成页复制到 `operators/index.html` 并注入首页入口。发布前核对算子总数、分类筛选、公式、别名、源码和 JSON 导出；页面上的“已核对”仅指指定表达式的跨实现检查，不是投资有效性判断。
