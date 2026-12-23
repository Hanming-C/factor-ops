"""Build the offline dictionary. Requires Node + mathjax-full@3.2.2 at build time."""
import argparse
import ast
import inspect
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import ashare_ops as ops


def collect():
    formulas=json.loads(Path(__file__).with_name('operator_formulas.json').read_text())
    if set(formulas)!=set(ops.names()):
        raise ValueError('公式表与注册表不一致')
    df=runpy.run_path(str(ROOT/'examples/standalone_ops.py'))['df']
    rows={}
    for key in ops.names():
        spec=ops.describe(key)
        fn=ops.resolve(key)
        values=ops.compute(df,spec['example'])
        valid=int(np.isfinite(values).sum())
        if not valid or not values.index.equals(df.index):
            raise ValueError(key)
        rows[key]=dict(spec,aliases=spec.get('aliases',[]),latex=formulas[key],valid=valid,
                       length=len(df),code=inspect.getsource(fn),
                       source=Path(inspect.getfile(fn)).relative_to(ROOT).as_posix(),
                       line=inspect.getsourcelines(fn)[1])
    return rows


def build(out,parity):
    rows=collect()
    results=json.loads(parity.read_text())['results']
    for result in results:
        name=ast.parse(result['expression'],mode='eval').body.func.id
        spec=rows[ops.describe(name)['name']]
        if 'check' in spec or result['status']!='passed' or not result['points'] or result['mask_mismatch']:
            raise ValueError(result)
        spec['check']=result
    with tempfile.TemporaryDirectory() as tmp:
        svg=Path(tmp)/'svg.json'
        subprocess.run(['node',Path(__file__).with_name('operator_svg.cjs'),
                        Path(__file__).with_name('operator_formulas.json'),svg],check=True)
        for name,source in json.loads(svg.read_text()).items():
            if not isinstance(source,str) or 'merror' in source or not source.startswith('<svg'):
                raise ValueError(name)
            rows[name]['svg']=source
    data=dict(version=ops.__version__,rows=list(rows.values()),
              upstream=json.loads((ROOT/'upstream/LOCK.json').read_text())['commit'])
    html=Path(__file__).with_name('operator_template.html').read_text()
    out.parent.mkdir(exist_ok=True,parents=True)
    out.write_text(html.replace('@@JSON@@',json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')),encoding='utf-8')
    print(out,len(rows),len(results))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--parity',type=Path,required=True)
    args=parser.parse_args()
    build(args.out,args.parity)
