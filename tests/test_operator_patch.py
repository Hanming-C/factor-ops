"""算子补丁：能不能套、套完缺的算子是否补齐、以及补齐后是否与本库逐点一致。

三类断言各自独立：

* 补丁对**锁定的上游版本**是否还能干净套上（上游一改结构就要发现）；
* 没打补丁时，编译器是否**老实报缺**（不许假装支持）；
* 打上补丁后，15 个新算子是否**真能编译、真能算、且与本库逐点一致**。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from factor_ops import native, upstream  # noqa: E402

PATCH = ROOT / "integrations" / "agentmatrix" / "agentmatrix-operators.patch"
IGNORE = shutil.ignore_patterns(".git", "__pycache__", "*.pyc")

pytestmark = pytest.mark.skipif(not upstream.status()["available"],
                                reason="上游 checkout 未初始化（git submodule update --init）")


@pytest.fixture(scope="session")
def patched_upstream(tmp_path_factory) -> Path:
    """把补丁套到一份临时拷贝上（子模块工作区一直保持干净）。"""
    if not PATCH.is_file():
        pytest.skip("先生成补丁：python3 tools/build_operator_patch.py")
    target = tmp_path_factory.mktemp("patched") / "agentmatrix-research"
    shutil.copytree(upstream.locate(), target, ignore=IGNORE)
    subprocess.run(["git", "init", "-q"], cwd=target, check=True)
    applied = subprocess.run(["git", "apply", "-p1", str(PATCH)], cwd=target,
                             capture_output=True, text=True)
    assert applied.returncode == 0, applied.stderr[-500:]
    return target


def run_tool(tool: str, upstream_root: Path, *extra: str) -> subprocess.CompletedProcess:
    env = {"PATH": "/usr/bin:/bin", "PYTHONPATH": str(ROOT / "src"),
           "FACTOR_OPS_UPSTREAM": str(upstream_root)}
    return subprocess.run([sys.executable, str(ROOT / "tools" / tool), *extra],
                          cwd=ROOT, capture_output=True, text=True, env=env)


def test_patch_applies_to_pinned_upstream(patched_upstream: Path):
    """补丁里必须只有增加：不改上游既有实现，只多一个文件 + 登记新名字。"""
    diff = PATCH.read_text(encoding="utf-8")
    assert "operators_ext.py" in diff
    assert diff.count("deleted file mode") == 0
    removed = [line for line in diff.splitlines() if line.startswith("-") and not line.startswith("---")]
    assert removed == [], f"补丁里有删除行：{removed[:5]}"


def test_unpatched_upstream_is_reported_as_gap_not_supported():
    """没打补丁时：探测说不支持，编译器就必须报缺口（名字给目标的算子名）。"""
    capabilities = upstream.capabilities()["extension"]
    assert not any(capabilities.values()), "子模块不该带扩展算子；先检查是否误改了子模块"
    result = native.to_native("zscore(close)")
    assert result.status == native.STATUS_OP
    assert result.missing == ["ZSCORE"]
    assert native.to_native("industry_mean(close, industry)").missing == ["GROUP_MEAN"]


def test_patched_upstream_exposes_every_probe(patched_upstream: Path):
    probe = run_tool("operator_parity.py", patched_upstream, "--json")
    assert probe.returncode == 0, probe.stderr[-800:]
    payload = json.loads(probe.stdout)
    assert payload["missing"] == 0
    assert payload["failed"] == 0
    assert payload["passed"] == len(payload["results"]) >= 15


def test_patched_upstream_capabilities_all_true(patched_upstream: Path):
    code = ("import sys, json; sys.path.insert(0, 'src'); "
            "from factor_ops import upstream; "
            "print(json.dumps(upstream.capabilities()['extension'], ensure_ascii=False))")
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True,
                            env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(ROOT / "src"),
                                 "FACTOR_OPS_UPSTREAM": str(patched_upstream)})
    assert result.returncode == 0, result.stderr[-600:]
    extension = json.loads(result.stdout)
    from factor_ops import upstream as upstream_module
    assert len(extension) == len(upstream_module.EXTENSION_PROBES) and all(extension.values())


def test_patched_upstream_compiles_more_factors(patched_upstream: Path):
    """补丁前后：进目标词汇的条数与仍然缺的算子，都要有实际差别。"""
    import csv
    dictionary = patched_upstream.parent / 'fixture.csv'
    with dictionary.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.writer(handle)
        writer.writerow(['factor_id', 'calc_expr'])
        for n, expr in enumerate(['zscore(close)', 'max(close,open)', 'ts_median(close,5)',
                                  'industry_mean(close,industry)', 'ts_product(close,3)']):
            writer.writerow([f'HM:case{n}', expr])
    common = ['--dictionary',str(dictionary),'--compile-only','--out']
    for prefix, checkout in [('before',upstream.locate()), ('after',patched_upstream)]:
        out = patched_upstream.parent / prefix
        proc=run_tool('native_sync.py',checkout,*common,str(out))
        assert proc.returncode==0,proc.stderr[-500:]
        report=json.loads((out/'native_report.json').read_text())
        if prefix=='before':
            assert set(report['operator_gaps'])=={'ZSCORE','MAX2','TS_MEDIAN','GROUP_MEAN','TS_PRODUCT'}
        else:
            assert report['operator_gaps']=={} and report['native_compiled']==5


def test_product_registration(patched_upstream):
    assert 'TS_PRODUCT' in upstream.EXTENSION_PROBES
    result = run_tool('operator_parity.py', patched_upstream, '--json')
    checks = json.loads(result.stdout)['results']
    for op in ('TS_PRODUCT','SCALE','COV','DECAY_LINEAR'):
        row = next(x for x in checks if x['formula'].startswith(op+'('))
        assert row['status']=='passed' and row['points']>0 and not row['mask_mismatch'],row