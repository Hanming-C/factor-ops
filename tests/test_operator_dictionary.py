import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_dictionary():
    sys.path.insert(0,str(ROOT / 'tools'))
    from operator_dictionary import collect
    import ashare_ops as ops
    rows = collect()
    assert set(rows) == set(ops.names())
    for key, item in rows.items():
        assert item['latex'] and item['valid'] > 0 and 'def ' in item['code']
        assert item['aliases'] == ops.describe(key).get('aliases',[])
    assert len({v['id'] for v in rows.values()}) == len(rows)
